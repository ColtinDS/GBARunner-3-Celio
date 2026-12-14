#pragma once

u32 rubyCelioLinkStep(u32* regs, u32 linkAddress, bool receiveByWord, bool& handled);
void rubyCelioDisableSerial();
int rubyCelioSeat();
