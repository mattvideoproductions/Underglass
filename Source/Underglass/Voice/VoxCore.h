#pragma once
// Private insides shared by the engine (Vox.cpp) and the recipes (Recipes.cpp).
#include "Vox.h"
#include <cmath>
#include <cstring>
#include <vector>
#include <algorithm>
namespace Vox
{
constexpr float Tau=6.28318530718f;
struct Rng { uint32_t S=0x9e3779b9u; uint32_t Next(){S^=S<<13;S^=S>>17;S^=S<<5;return S;} float Uni(){return (Next()>>8)*(1.f/16777216.f);} float Range(float A,float B){return A+(B-A)*Uni();} float Bi(){return Uni()*2-1;} float Exp(){return -std::log(1.f-Uni()*.999f);} };
struct Material { const char* Name; float F0,Eta,D0; int Modes; int Style; float Tilt; float Noise,NoiseHz,NoiseSec; float ContactMs; float Gain; };
extern const Material Mats[NumMat];
struct Ping { int At=0,Len=1; float Amp=0; };                        // a force pulse into the modal bank
struct NoiseL { int At=0,Att=1; float Amp=0,Dec=.999f,F=1000,FMul=1,FEnd=0,Q=1; float Env=0,S1=0,S2=0; int Mode=1; bool Live=false; }; // Mode 0 low, 1 band, 2 high
struct ToneL { int At=0,Att=48; float Amp=0,Dec=.999f,F=440,FMul=1,FEnd=0,C=1,S=0,Env=0; bool Live=false; };
struct GrainL { const int16_t* D=nullptr; int Len=0; float Pos=0,Step=1,Amp=0; int At=0; };
enum GenType:int { GenNone,GenRoll,GenPropRoll,GenWater,GenBuzz,GenSteps,GenRain,GenHiss,GenFlutter,GenHum,GenSlide,GenPulley,GenRoof,GenFount };
struct Voice
{
	bool On=false; int Fam=-1; uint32_t Key=0; float Pri=1; bool Ambient=false; int Age=0;
	int NM=0; float A1[MaxModes],A2[MaxModes],G[MaxModes],Y1[MaxModes],Y2[MaxModes],Hz[MaxModes]; float ModeEnergy=0;
	Ping Pings[MaxPings]; int NP=0; float DirectNoise=0;
	NoiseL Noise[MaxNoiseWide]; int NoiseCap=MaxNoise; /* long one-shots with many bursts widen this */ ToneL Tone[MaxTones]; GrainL Grain[MaxGrains];
	// loop state
	int Gen=GenNone; float Level=0,LevelGoal=0,GenRate=1,RateGoal=1,Hold=0,Acc=0,Acc2=0,Phase=0,F=200,Size=100; int Mat=0;
	// place
	float X=0,Y=0,Z=0,Wet=0,Damp=0,Occ=0,Bus=1; bool Placed=false,First=true; float GL=0,GR=0,Send=0,Lp=1,L1=0,L2=0,Trim=1;
	Rng R;
};
struct Ctx // what a recipe works with
{
	Voice& V; Rng& R; const Cmd& C; float S;/*strength*/ float Size;/*uu*/ float Wet,Damp,Pitch,Rate_,Hard; int Mat;
	const int16_t* Bank[5][8]; int BankLen[5][8]; int BankN[5];
	// builders; times in seconds
	void Modal(int M,float SizeUU,float Level,float DecayMul=1,float PitchMul=1);
	void Hit(float At,float Amp,float ContactMs);
	void NoiseBurst(float At,float Amp,float Hz,float Q,float Attack,float Sec,float HzEnd=0,int Mode=1);
	void Tone(float At,float Amp,float Hz,float Sec,float HzEnd=0,float Attack=.001f);
	void Bubble(float At,float Amp,float Hz,float Chirp=.1f);
	void Sample(int Group,float At,float Amp,float Step);
	void Impact(int M,float SizeUU,float Strength,float Hardness,float At=0,float PitchMul=1); // full struck-object model
};
typedef void (*Recipe)(Ctx&);
struct Family { const char* Name; Recipe Fn; float Pri; int Gen; bool Ambient; float Trim; };
extern const Family Families[]; extern const int FamilyCount;
void GenTick(Voice& V,int Frames);      // loops: schedule the next grains
}
