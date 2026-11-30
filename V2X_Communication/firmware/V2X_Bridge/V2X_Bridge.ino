// Identical firmware on both ESP32s. Opaque 80-byte encrypted frames, no AES keys.
#include <Arduino.h>
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include <esp_arduino_version.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>

constexpr uint8_t CHANNEL = 1;
constexpr size_t FRAME_SIZE = 80;
const uint8_t BROADCAST[6] = {255,255,255,255,255,255};
struct Frame { uint8_t mac[6]; uint8_t bytes[FRAME_SIZE]; };
QueueHandle_t incoming;
char line[164];
size_t used = 0;
bool overflow = false;
portMUX_TYPE dropMux = portMUX_INITIALIZER_UNLOCKED;
uint32_t dropped = 0;

void receiveFrame(const uint8_t *mac,const uint8_t *data,int len) {
  if (len != FRAME_SIZE || memcmp(data,"V2X1",4) || data[4] != 1) return;
  Frame f;
  memcpy(f.mac,mac,6);memcpy(f.bytes,data,FRAME_SIZE);
  if (xQueueSend(incoming,&f,0) != pdTRUE) {
    portENTER_CRITICAL(&dropMux); ++dropped; portEXIT_CRITICAL(&dropMux);
  }
}
#if ESP_ARDUINO_VERSION_MAJOR >= 3
void onReceive(const esp_now_recv_info_t *info,const uint8_t *data,int len) {
  receiveFrame(info->src_addr,data,len);
}
#else
void onReceive(const uint8_t *mac,const uint8_t *data,int len) {
  receiveFrame(mac,data,len);
}
#endif

int nibble(char c) {
  if (c>='0' && c<='9') return c-'0';
  if (c>='a' && c<='f') return c-'a'+10;
  if (c>='A' && c<='F') return c-'A'+10;
  return -1;
}
void ready() { Serial.printf("READY V2X1 %s CHANNEL=%u\n",WiFi.macAddress().c_str(),CHANNEL); }
void processLine() {
  if (overflow) { Serial.println("ERR OVERLONG"); return; }
  if (used==4 && memcmp(line,"PING",4)==0) { ready();return; }
  if (used!=163 || memcmp(line,"TX ",3)) { if(used) Serial.println("ERR FRAME"); return; }
  uint8_t packet[FRAME_SIZE];
  for (size_t i=0;i<FRAME_SIZE;++i) {
    int a=nibble(line[3+i*2]), b=nibble(line[4+i*2]);
    if(a<0 || b<0) { Serial.println("ERR HEX"); return; }
    packet[i]=(a<<4)|b;
  }
  if(memcmp(packet,"V2X1",4) || packet[4]!=1) { Serial.println("ERR VERSION");return; }
  esp_err_t result=esp_now_send(BROADCAST,packet,FRAME_SIZE);
  if(result==ESP_OK) Serial.println("QUEUED"); // Submission only, NOT delivery/authentication.
  else Serial.printf("ERR SEND %d\n",int(result));
}
void fail(const char *message) { Serial.println(message);while(true) delay(1000); }
void setup() {
  Serial.begin(115200);delay(1000);
  incoming=xQueueCreate(16,sizeof(Frame));
  if(!incoming) fail("ERR QUEUE");
  WiFi.mode(WIFI_STA);WiFi.disconnect();
  if(esp_wifi_set_channel(CHANNEL,WIFI_SECOND_CHAN_NONE)!=ESP_OK) fail("ERR CHANNEL");
  if(esp_now_init()!=ESP_OK) fail("ERR ESPNOW");
  esp_now_peer_info_t peer={};
  memcpy(peer.peer_addr,BROADCAST,6);peer.channel=CHANNEL;peer.ifidx=WIFI_IF_STA;peer.encrypt=false;
  if(esp_now_add_peer(&peer)!=ESP_OK) fail("ERR PEER");
  if(esp_now_register_recv_cb(onReceive)!=ESP_OK) fail("ERR CALLBACK");
  ready();
}
void loop() {
  Frame f;
  for(int n=0;n<4 && xQueueReceive(incoming,&f,0)==pdTRUE;++n) {
    Serial.print("RX ");
    for(int i=0;i<6;++i) Serial.printf("%02x",f.mac[i]);
    Serial.print(' ');
    for(size_t i=0;i<FRAME_SIZE;++i) Serial.printf("%02x",f.bytes[i]);
    Serial.println();
  }
  for(int n=0;n<256 && Serial.available();++n) {
    char c=char(Serial.read());
    if(c=='\n') { processLine();used=0;overflow=false; }
    else if(c!='\r' && !overflow) {
      if(used<sizeof(line)) line[used++]=c;
      else overflow=true;
    }
  }
  portENTER_CRITICAL(&dropMux);uint32_t lost=dropped;dropped=0;portEXIT_CRITICAL(&dropMux);
  if(lost) Serial.printf("DROP %lu\n",(unsigned long)lost);
  delay(1);
}
