/*
 * Urbex laser tripwire node
 * ESP32 + nRF24L01(+PA/LNA) + MFRC522 RFID + laser + photodiode/LDR receiver
 *
 * Talks to the wrist computer (Raspberry Pi 5 running urbex_wrist_computer_v3.py).
 * Protocol (little-endian, must match the Python file):
 *   Packet node -> Pi, 13 bytes: magic 0xA7 | type | node | state | seq u16 | batt_mV u16 | beam u16 | aux u16 | crc8
 *   Command Pi -> node, 4 bytes (arrives in the ACK payload): magic | cmd | arg | crc8
 *
 * Libraries (Arduino Library Manager): "RF24" by TMRh20, "MFRC522" by GithubCommunity.
 * NOT COMPILED OR BENCH-TESTED on hardware yet - treat the first run as a bring-up session.
 */
#include <SPI.h>
#include <RF24.h>
#include <MFRC522.h>

// ============================ USER CONFIG ==================================
#define NODE_ID          1
#define NETWORK_KEY      0x5A                 // must equal TRIPWIRE_NETWORK_KEY on the Pi
static const byte     RADIO_ADDR[6] = "URBX1";
static const uint8_t  RADIO_CHANNEL = 108;

// Pins (ESP32 DevKit, shared VSPI bus: SCK 18, MISO 19, MOSI 23)
static const uint8_t PIN_NRF_CE   = 16;
static const uint8_t PIN_NRF_CSN  = 17;
static const uint8_t PIN_RFID_SS  = 5;
static const uint8_t PIN_RFID_RST = 27;
static const uint8_t PIN_LASER    = 25;       // drive through an NPN/MOSFET, not directly
static const uint8_t PIN_BEAM_ADC = 34;       // input-only ADC1: photodiode/LDR divider (high = beam present)
static const uint8_t PIN_BATT_ADC = 35;       // input-only ADC1: 100k/100k divider from the battery
static const uint8_t PIN_AUX_ADC  = 32;       // optional analog module (MQ/flame/thermistor) - 3.3 V MAX!
static const uint8_t PIN_LED      = 2;
static const uint8_t PIN_BUZZER   = 26;       // optional local siren (via transistor)
static const bool    ENABLE_LOCAL_SIREN = false;   // false = silent, alert goes to the wrist only

// Behaviour
static const uint32_t EXIT_DELAY_MS      = 8000;   // time to walk away after arming
static const uint16_t MIN_BEAM_LEVEL     = 600;    // below this the beam is considered misaligned (0-4095)
static const float    TRIP_FRACTION      = 0.50f;  // trip when beam < 50 % of armed baseline
static const uint32_t TRIP_DEBOUNCE_MS   = 30;     // beam must stay broken this long
static const uint32_t HEARTBEAT_MS       = 2000;
static const uint32_t TRIPPED_TX_MS      = 500;    // faster packets while tripped so ACK arrives quickly
static const uint16_t AUX_ALERT_LEVEL    = 3000;   // raw ADC; tune for your sensor
static const uint32_t AUX_WARMUP_MS      = 60000;  // MQ sensors need a warm-up
static const uint32_t AUX_ALERT_REPEAT_MS = 30000;

// Authorised RFID cards (4-byte UIDs). Unknown cards print their UID on Serial so you can add them.
// MIFARE UIDs are easy to clone: this keeps honest people honest, it is not high security.
static const uint8_t AUTH_UIDS[][4] = {
  {0xDE, 0xAD, 0xBE, 0xEF},
};
// ===========================================================================

enum State : uint8_t { DISARMED = 0, ARMED = 1, TRIPPED = 2, FAULT = 3, ARMING = 4 };
enum Evt   : uint8_t { EVT_HEARTBEAT = 1, EVT_TRIP, EVT_STATE, EVT_ALIGN_FAULT, EVT_AUX_ALERT, EVT_RFID_DENIED };
enum Cmd   : uint8_t { CMD_NOP = 0, CMD_ARM, CMD_DISARM, CMD_ACK, CMD_IDENTIFY };

struct __attribute__((packed)) Packet {
  uint8_t magic, type, node, state;
  uint16_t seq, batt_mv, beam, aux;
  uint8_t crc;
};
struct __attribute__((packed)) Command { uint8_t magic, cmd, arg, crc; };
static_assert(sizeof(Packet) == 13, "Packet must be 13 bytes");

RF24 radio(PIN_NRF_CE, PIN_NRF_CSN);
MFRC522 rfid(PIN_RFID_SS, PIN_RFID_RST);

State    state = DISARMED;
uint16_t seqCounter = 0;
uint16_t lastBeam = 0, lastAux = 0, baseline = 0, tripThreshold = 0;
uint8_t  pendingEvent = 0;                // announced (and retried) until the Pi ACKs it
uint32_t lastTxMs = 0, lastSampleMs = 0, lastRfidMs = 0, rfidCooldownUntil = 0;
uint32_t armingStartedMs = 0, belowSinceMs = 0, goodSinceMs = 0, lastAuxAlertMs = 0, bootMs = 0;
bool     belowActive = false, goodActive = false, auxHigh = false;

// ---------------------------------------------------------------- helpers
uint8_t crc8(const uint8_t *data, size_t len) {
  uint8_t crc = NETWORK_KEY;
  while (len--) {
    crc ^= *data++;
    for (uint8_t i = 0; i < 8; i++)
      crc = (crc & 0x80) ? (uint8_t)((crc << 1) ^ 0x07) : (uint8_t)(crc << 1);
  }
  return crc;
}

uint16_t readAnalog(uint8_t pin, uint8_t samples = 4) {
  uint32_t sum = 0;
  for (uint8_t i = 0; i < samples; i++) sum += analogRead(pin);
  return sum / samples;
}

uint16_t readBatteryMv() { return (uint16_t)(analogReadMilliVolts(PIN_BATT_ADC) * 2); }  // 1:1 divider

void blinkLed(uint8_t times, uint16_t ms) {
  for (uint8_t i = 0; i < times; i++) { digitalWrite(PIN_LED, HIGH); delay(ms); digitalWrite(PIN_LED, LOW); delay(ms); }
}

void setState(State s, uint8_t announce) {
  state = s;
  if (announce) pendingEvent = announce;
  digitalWrite(PIN_LASER, (s == DISARMED) ? LOW : HIGH);   // laser on while arming/armed/tripped/fault
  if (s != TRIPPED) digitalWrite(PIN_BUZZER, LOW);
  belowActive = false; goodActive = false;
  Serial.printf("state -> %d\n", (int)s);
}

// ---------------------------------------------------------------- commands
void requestArm() {                       // exit delay lets you walk out of the beam
  armingStartedMs = millis();
  setState(ARMING, EVT_STATE);
}

void beginArming() {                      // runs after the exit delay: measure the beam
  digitalWrite(PIN_LASER, HIGH);
  delay(200);
  uint32_t sum = 0;
  for (int i = 0; i < 32; i++) { sum += analogRead(PIN_BEAM_ADC); delay(2); }
  baseline = sum / 32;
  if (baseline < MIN_BEAM_LEVEL) {
    setState(FAULT, EVT_ALIGN_FAULT);     // misaligned or blocked; auto-retries when the beam is good for 1 s
  } else {
    tripThreshold = (uint16_t)(baseline * TRIP_FRACTION);
    setState(ARMED, EVT_STATE);
  }
}

void handleCommand(const uint8_t *buf, uint8_t n) {
  if (n < sizeof(Command)) return;
  Command c; memcpy(&c, buf, sizeof(c));
  if (c.magic != 0xA7 || crc8(buf, sizeof(c) - 1) != c.crc) return;
  switch (c.cmd) {
    case CMD_ARM:      if (state == DISARMED || state == FAULT || state == TRIPPED) requestArm(); break;
    case CMD_DISARM:   if (state != DISARMED) setState(DISARMED, EVT_STATE); break;
    case CMD_ACK:      if (state == TRIPPED) requestArm(); break;   // wrist acknowledged the alarm: re-arm
    case CMD_IDENTIFY: blinkLed(6, 80); break;
    default: break;
  }
}

// ---------------------------------------------------------------- radio
bool sendEvent(uint8_t type) {
  Packet p;
  p.magic = 0xA7; p.type = type; p.node = NODE_ID; p.state = (uint8_t)state;
  p.seq = seqCounter++; p.batt_mv = readBatteryMv(); p.beam = lastBeam; p.aux = lastAux;
  p.crc = crc8((const uint8_t *)&p, sizeof(p) - 1);
  bool ok = radio.write(&p, sizeof(p));
  if (ok && radio.available()) {          // ACK payload = command from the wrist
    uint8_t n = radio.getDynamicPayloadSize();
    if (n > 0 && n <= 32) { uint8_t buf[32]; radio.read(buf, n); handleCommand(buf, n); }
    else radio.flush_rx();
  }
  return ok;
}

// ---------------------------------------------------------------- RFID
bool uidAuthorised(const MFRC522::Uid &uid) {
  if (uid.size != 4) return false;
  for (size_t i = 0; i < sizeof(AUTH_UIDS) / sizeof(AUTH_UIDS[0]); i++)
    if (memcmp(uid.uidByte, AUTH_UIDS[i], 4) == 0) return true;
  return false;
}

void pollRfid(uint32_t now) {
  if (now - lastRfidMs < 100 || now < rfidCooldownUntil) return;
  lastRfidMs = now;
  if (!rfid.PICC_IsNewCardPresent() || !rfid.PICC_ReadCardSerial()) return;
  rfidCooldownUntil = now + 1500;
  Serial.print("card:");
  for (byte i = 0; i < rfid.uid.size; i++) Serial.printf(" %02X", rfid.uid.uidByte[i]);
  Serial.println();
  if (uidAuthorised(rfid.uid)) {
    if (state == DISARMED || state == FAULT) requestArm();
    else setState(DISARMED, EVT_STATE);   // armed, arming or tripped -> disarm
    blinkLed(2, 60);
  } else {
    pendingEvent = EVT_RFID_DENIED;
    blinkLed(4, 40);
  }
  rfid.PICC_HaltA();
  rfid.PCD_StopCrypto1();
}

// ---------------------------------------------------------------- setup / loop
void setup() {
  Serial.begin(115200);
  setCpuFrequencyMhz(80);                 // plenty for this job, saves battery
  pinMode(PIN_LASER, OUTPUT);  digitalWrite(PIN_LASER, LOW);
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT); digitalWrite(PIN_BUZZER, LOW);
  analogReadResolution(12);
  bootMs = millis();

  SPI.begin();                            // shared VSPI: nRF24 and RC522 use different CS pins
  rfid.PCD_Init();

  if (!radio.begin()) {
    Serial.println("nRF24 not responding - check wiring and the 3.3 V supply/capacitor");
    while (true) { blinkLed(1, 150); }
  }
  radio.setChannel(RADIO_CHANNEL);
  radio.setDataRate(RF24_250KBPS);
  radio.setPALevel(RF24_PA_HIGH);
  radio.setCRCLength(RF24_CRC_16);
  radio.enableDynamicPayloads();
  radio.enableAckPayload();
  radio.setRetries(5, 15);
  radio.openWritingPipe(RADIO_ADDR);
  radio.stopListening();

  setState(DISARMED, EVT_STATE);
  blinkLed(3, 100);
}

void loop() {
  uint32_t now = millis();

  // 1) Sample sensors every 5 ms
  if (now - lastSampleMs >= 5) {
    lastSampleMs = now;
    lastBeam = readAnalog(PIN_BEAM_ADC);
    lastAux  = readAnalog(PIN_AUX_ADC);

    if (state == ARMED) {
      if (lastBeam < tripThreshold) {
        if (!belowActive) { belowActive = true; belowSinceMs = now; }
        else if (now - belowSinceMs >= TRIP_DEBOUNCE_MS) {
          setState(TRIPPED, EVT_TRIP);
          if (ENABLE_LOCAL_SIREN) digitalWrite(PIN_BUZZER, HIGH);
        }
      } else belowActive = false;
    } else if (state == FAULT) {
      if (lastBeam >= MIN_BEAM_LEVEL) {
        if (!goodActive) { goodActive = true; goodSinceMs = now; }
        else if (now - goodSinceMs >= 1000) beginArming();
      } else goodActive = false;
    } else if (state == ARMING && now - armingStartedMs >= EXIT_DELAY_MS) {
      beginArming();
    }

    // Optional analog module alert (after warm-up, rate limited)
    if (now - bootMs > AUX_WARMUP_MS && lastAux > AUX_ALERT_LEVEL &&
        now - lastAuxAlertMs > AUX_ALERT_REPEAT_MS) {
      lastAuxAlertMs = now;
      pendingEvent = EVT_AUX_ALERT;
    }
  }

  // 2) RFID arm/disarm
  pollRfid(now);

  // 3) Radio: retry a pending event every 100 ms, otherwise heartbeat
  if (pendingEvent && now - lastTxMs >= 100) {
    lastTxMs = now;
    if (sendEvent(pendingEvent)) pendingEvent = 0;
  } else if (!pendingEvent) {
    uint32_t interval = (state == TRIPPED) ? TRIPPED_TX_MS : HEARTBEAT_MS;
    if (now - lastTxMs >= interval) { lastTxMs = now; sendEvent(EVT_HEARTBEAT); }
  }

  // 4) Status LED: ARMED slow blink, ARMING fast blink, TRIPPED/FAULT rapid
  uint32_t period = (state == ARMED) ? 1000 : (state == ARMING) ? 300 : (state == DISARMED) ? 0 : 100;
  digitalWrite(PIN_LED, (period && (now / (period / 2)) % 2 == 0 && (state != ARMED || now % 1000 < 40)) ? HIGH : LOW);
}
