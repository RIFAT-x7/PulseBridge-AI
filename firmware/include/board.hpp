#pragma once
#if PB_SIMULATED
constexpr int recordButton = 4, statusLed = 5;
constexpr int sdCs = 10, sdMosi = 11, sdClk = 12, sdMiso = 13;
#else
extern int recordButton, statusLed, sdCs, sdMosi, sdClk, sdMiso;
extern int audioBclk, audioWs, audioData, pulseSda, pulseScl;
void loadBoardProfile();
void pollBoardProvisioning();
#endif
