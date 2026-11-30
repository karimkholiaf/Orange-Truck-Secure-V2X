// Dashboard-only variant. Motors stop if drive refresh is absent for 600 ms.
#include <Servo.h>

#define STEERING_PIN 3   // choose any PWM-capable pin (ex: 3)
Servo steeringServo;
int angle = 90;
int steeringCenter = 94;   // straight position
int steeringLeftMax  = 130;   // adjust after calibration
int steeringRightMax  = 60;  // adjust after calibration

// Motors
#define DIR1 4    // Right motor direction
#define PWM1 5    // Right motor PWM
#define DIR2 7    // Left motor direction
#define PWM2 6    // Left motor PWM

// Relay Controlled Lights (NC Logic: HIGH = OFF, LOW = ON)
#define FRONT_LIGHT_PIN 2
#define BACK_LIGHT_PIN  13

// Five-sensor wiring confirmed by user, 2026-11-16.
// CH1 left-front D8/A0; CH2 left-rear D9/A3.
// CH3 right-front D10/A1; CH4 right-rear D11/A2; CH5 rear D12/A4.
// Each sensor has its own TRIG and ECHO; D13 remains the light relay.
#define TRIG1 8
#define ECHO1 A0
#define TRIG2 9
#define ECHO2 A3
#define TRIG3 10
#define ECHO3 A1
#define TRIG4 11
#define ECHO4 A2
#define TRIG5 12
#define ECHO5 A4

#define MQ2_D0 15         // Pins A1-A5 can act as digital pins, A1=15
#define MIN_DISTANCE 10   // optional: stop if obstacle closer than 10 cm

// --- Global speed variables ---
bool smoke_flag = false;
unsigned long lastMotionCommandTime = 0;
const unsigned long DRIVE_TIMEOUT_MS = 600;
int carSpeed = 100;          // default speed
enum Direction {STOP, FORWARD, BACKWARD} currentDir = STOP;

// --- Light Flashing Variables ---
bool isFlashing = false;         // Global flag to track if flashing mode is active
bool flashState = false;         // Keeps track of physical toggle phase (ON/OFF)
unsigned long lastFlashTime = 0; // Stores last timestamp the lights toggled
const long flashInterval = 125;  // 125ms interval = 250ms total cycle (4 Hz)

// Forward declaration of functions
void applyDifferential();
void handleFlashing();

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(40);

  // Initialize Light Relays (Set HIGH so they default to OFF initially per NC logic)
  pinMode(FRONT_LIGHT_PIN, OUTPUT);
  pinMode(BACK_LIGHT_PIN, OUTPUT);
  digitalWrite(FRONT_LIGHT_PIN, HIGH); 
  digitalWrite(BACK_LIGHT_PIN, HIGH);

  // Motor pins
  pinMode(DIR1, OUTPUT);
  pinMode(DIR2, OUTPUT);
  pinMode(PWM1, OUTPUT);
  pinMode(PWM2, OUTPUT);

  // Ultrasonic pins
  pinMode(TRIG1, OUTPUT); pinMode(ECHO1, INPUT);
  pinMode(TRIG2, OUTPUT); pinMode(ECHO2, INPUT);
  pinMode(TRIG3, OUTPUT); pinMode(ECHO3, INPUT);
  pinMode(TRIG4, OUTPUT); pinMode(ECHO4, INPUT);
  pinMode(TRIG5, OUTPUT); pinMode(ECHO5, INPUT);
  
  steeringServo.attach(STEERING_PIN);
  steeringServo.write(steeringCenter);  // start straight
  turn(steeringCenter);
  stopMotors();
  Serial.println("DASHBOARD_WATCHDOG_V1");
}

// ===== Motor functions =====
void setMotor(int dirPin, int pwmPin, int speed, bool forward) {
  digitalWrite(dirPin, forward ? HIGH : LOW);
  speed = constrain(speed, 0, 255);
  analogWrite(pwmPin, speed);
}

void forward(int speed) {
  currentDir = FORWARD;
  carSpeed = speed;
  applyDifferential();
}

void backward(int speed) {
  currentDir = BACKWARD;
  carSpeed = speed;
  applyDifferential();
}

void turn(int angle_e) {
  angle = constrain(angle_e, steeringRightMax, steeringLeftMax);
  steeringServo.write(angle);
  applyDifferential(); // Dynamically recalculate speeds immediately if rolling
}

void stopMotors() {
  currentDir = STOP;
  analogWrite(PWM1, 0);
  analogWrite(PWM2, 0);
}

void reportState() {
  Serial.print("STATE ");
  Serial.print(currentDir == STOP ? "stopped" : currentDir == FORWARD ? "forward" : "reverse");
  Serial.print(' '); Serial.print(currentDir == STOP ? 0 : carSpeed);
  Serial.print(' '); Serial.println(angle);
}

// ===== Command parser =====
void processCommand(String cmd){
  cmd.trim(); cmd.toLowerCase();
  if (cmd == "f" || cmd.startsWith("f ") || cmd == "b" || cmd.startsWith("b ")) lastMotionCommandTime = millis();
  
  if(cmd == "status") {
    Serial.println("DASHBOARD_WATCHDOG_V1");
  }
  else if(cmd == "f") {
    forward(carSpeed);
  }
  else if(cmd.startsWith("f ")){
    carSpeed = cmd.substring(2).toInt();   // update global speed
    forward(carSpeed);                     // use it
  }
  else if(cmd == "b") {
    backward(carSpeed);
  }
  else if(cmd.startsWith("b ")) {
    backward(cmd.substring(2).toInt());
  }
  else if(cmd.startsWith("t ")){
    angle = cmd.substring(2).toInt();
    turn(angle);
  }
  else if(cmd == "s") {
    stopMotors();
  }
  else if(cmd.startsWith("speed=")){
    carSpeed = cmd.substring(6).toInt();
    Serial.print("⚡ Speed updated to "); Serial.println(carSpeed);
    applyDifferential();
  }
  // --- Relay Controls ---
  else if(cmd == "lon") { 
    isFlashing = false;                   // Disable flashing if explicit ON request arrives
    digitalWrite(FRONT_LIGHT_PIN, LOW);   // LOW turns Normally Closed relay ON
    digitalWrite(BACK_LIGHT_PIN, LOW);
    Serial.println("Lights: ON");
  }
  else if(cmd == "loff") { 
    isFlashing = false;                   // Disable flashing if explicit OFF request arrives
    digitalWrite(FRONT_LIGHT_PIN, HIGH);  // HIGH turns Normally Closed relay OFF
    digitalWrite(BACK_LIGHT_PIN, HIGH);
    Serial.println("Lights: OFF");
  }
  // --- Updated Flash Command Mappings ---
  else if(cmd == "flashon") {
    isFlashing = true;                    // Enable background flash engine
    lastFlashTime = millis();             // Sync target start timer
    Serial.println("Lights: FLASHING TURNED ON (4Hz)");
  }
  else if(cmd == "flashoff") {
    isFlashing = false;                   // Disable background flash engine
    digitalWrite(FRONT_LIGHT_PIN, HIGH);  // Explicitly turn relays OFF (NC Logic)
    digitalWrite(BACK_LIGHT_PIN, HIGH);
    Serial.println("Lights: FLASHING TURNED OFF");
  }
  else if(cmd == "park"){
    stopMotors();
    turn(steeringCenter);
  }
  else {
    Serial.println("Unknown command: " + cmd);
  }
  reportState();
}

// Sequential, non-blocking ranging. One ping every 60 ms to reduce cross-talk.
// RANGE channel centimetres; -1 = no echo/out of range, NEVER "clear".
const byte rangeTrig[5] = {TRIG1, TRIG2, TRIG3, TRIG4, TRIG5};
const byte rangeEcho[5] = {ECHO1, ECHO2, ECHO3, ECHO4, ECHO5};
byte rangeChannel = 0, rangePhase = 0;
unsigned long rangeNext = 0, rangeStarted = 0, rangeRise = 0;
void finishRange(long cm) {
  Serial.print("RANGE "); Serial.print(rangeChannel + 1); Serial.print(' '); Serial.println(cm);
  rangeChannel = (rangeChannel + 1) % 5;
  rangePhase = 0; rangeNext = millis() + 60;
}
void pollRanges() {
  unsigned long us = micros();
  if (rangePhase == 0) {
    if ((long)(millis() - rangeNext) < 0) return;
    digitalWrite(rangeTrig[rangeChannel], LOW); delayMicroseconds(2);
    digitalWrite(rangeTrig[rangeChannel], HIGH); delayMicroseconds(10);
    digitalWrite(rangeTrig[rangeChannel], LOW);
    rangeStarted = micros(); rangePhase = 1;
  } else if (us - rangeStarted > 25000UL) {
    finishRange(-1);
  } else if (rangePhase == 1 && digitalRead(rangeEcho[rangeChannel])) {
    rangeRise = us; rangePhase = 2;
  } else if (rangePhase == 2 && !digitalRead(rangeEcho[rangeChannel])) {
    unsigned long pulse = us - rangeRise;
    long cm = (pulse + 29) / 58;
    finishRange(cm >= 2 && cm <= 400 ? cm : -1);
  }
}

void loop(){
  // Non-blocking running service checks if background flashing engine is active
  handleFlashing();
  pollRanges();
  if (currentDir != STOP && millis() - lastMotionCommandTime > DRIVE_TIMEOUT_MS) {
    stopMotors(); Serial.println("WATCHDOG STOP"); reportState();
  }

  // Never wait for a whole serial line while timing an echo or servicing watchdog.
  static char input[64]; static byte used = 0; static bool overflow = false;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') {
      input[used] = 0;
      if (!overflow && !smoke_flag) processCommand(String(input));
      used = 0; overflow = false;
    } else if (c != '\r') {
      if (used < sizeof(input)-1 && !overflow) input[used++] = c;
      else overflow = true;
    }
  }
}

// ===== Non-Blocking Flashing Function =====
void handleFlashing() {
  if (!isFlashing) return; // Exit loop immediately if flashing mode isn't requested

  unsigned long currentMillis = millis();
  if (currentMillis - lastFlashTime >= flashInterval) {
    lastFlashTime = currentMillis; // Step forward time verification baseline
    flashState = !flashState;      // Toggle light tracking state invert value

    if (flashState) {
      digitalWrite(FRONT_LIGHT_PIN, LOW);  // Turn relays ON (NC Logic)
      digitalWrite(BACK_LIGHT_PIN, LOW);
    } else {
      digitalWrite(FRONT_LIGHT_PIN, HIGH); // Turn relays OFF (NC Logic)
      digitalWrite(BACK_LIGHT_PIN, HIGH);
    }
  }
}

// ===== Differential Driving Logic =====
void applyDifferential() {
  if (currentDir == STOP) {
    stopMotors();
    return;
  }

  int baseSpeed = carSpeed;
  int leftSpeed = baseSpeed;
  int rightSpeed = baseSpeed;
  float maxBoost = 0.40; // Max 40% speed addition to outer wheel
  
  if(angle > steeringCenter){ // LEFT turn
    float ratio = (float)(angle - steeringCenter) / (steeringLeftMax - steeringCenter);
    int boost = baseSpeed * maxBoost * ratio;
    rightSpeed = baseSpeed + boost;
  }
  else if(angle < steeringCenter){ // RIGHT turn
    float ratio = (float)(steeringCenter - angle) / (steeringCenter - steeringRightMax);
    int boost = baseSpeed * maxBoost * ratio;
    leftSpeed = baseSpeed + boost;
  }
  
  leftSpeed  = constrain(leftSpeed, 0, 255);
  rightSpeed = constrain(rightSpeed, 0, 255);
  
  bool backwardFlag = (currentDir == BACKWARD);
  setMotor(DIR1, PWM1, rightSpeed, backwardFlag);
  setMotor(DIR2, PWM2, leftSpeed, backwardFlag);
}