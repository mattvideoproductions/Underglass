// Engine: command queue, voices, space (3 impulse responses), limiter.
#include "Vox.h"
#include "VoxCore.h"
#include <cstdio>
#include <cstdlib>
namespace Vox
{
const Material Mats[NumMat]={
//  name       f0    eta     d0  modes style tilt noise  noiseHz sec    contact gain
	{"wood",    230, .016f,   9,  24, 0, .9f,  .35f, 2600, .006f, .55f, 1.0f},
	{"clay",    540, .0048f,  4,  26, 1, .7f,  .22f, 3400, .003f, .35f, .9f},
	{"ceramic",1150, .0015f,  2,  22, 1, .5f,  .14f, 5200, .002f, .24f, .75f},
	{"glass",  1500, .0013f, 2.4f,20, 2, .4f,  .10f, 7000, .0015f,.20f, .7f},
	{"brass",   760, .0008f, 3.0f, 32, 3, .45f, .07f, 5000, .002f, .25f, .65f},
	{"tin",     390, .0042f,  7,  40, 4, .5f,  .30f, 4200, .009f, .30f, .85f},
	{"stone",   950, .013f,  28,  18, 4, .8f,  .45f, 3000, .004f, .30f, .9f},
	{"paper",   170, .11f,   45,  16, 4, 1.3f, .85f, 1400, .034f, 1.2f, .7f},
	{"leaf",    260, .13f,   65,  12, 4, .7f,  1.1f, 4600, .020f, 1.5f, .55f},
	{"soil",     95, .24f,   55,  12, 4, 1.1f, .80f,  850, .036f, 3.0f, .9f},
	{"moss",     75, .34f,   65,  12, 4, 1.2f, .60f,  560, .030f, 6.0f, .8f},
	{"chitin", 1500, .024f,  30,  16, 1, .6f,  .35f, 5200, .0025f,.22f, .6f},
	{"cork",    620, .058f,  40,  14, 0, .9f,  .42f, 1700, .006f, .9f,  .85f},
	{"fungus",  135, .15f,   32,  12, 4, 1.1f, .35f,  700, .025f, 4.0f, .8f},
	{"gel",      85, .28f,   32,  10, 4, 1.3f, .45f,  900, .030f, 6.0f, .9f},
	{"ice",    1900, .0032f,  6,  20, 2, .35f, .30f, 6500, .002f, .18f, .7f},
};
const char* MatName(int M){return M>=0&&M<NumMat?Mats[M].Name:"wood";}
int MatFromName(const char* N){for(int i=0;i<NumMat;i++)if(!std::strcmp(N,Mats[i].Name))return i;if(!std::strcmp(N,"metal"))return Brass;return -1;}
int NumFamilies(){return FamilyCount;}
int FamilyId(const char* N){for(int i=0;i<FamilyCount;i++)if(!std::strcmp(N,Families[i].Name))return i;return -1;}
const char* FamilyName(int Id){return Id>=0&&Id<FamilyCount?Families[Id].Name:"";}
bool FamilyLoops(int Id){return Id>=0&&Id<FamilyCount&&Families[Id].Gen!=GenNone;}

// ---------------------------------------------------------------- builders
static int Samp(float Sec){return (int)(Sec*Rate);}
static float DecPer(float Sec){return Sec<=0?0:std::exp(-6.91f/(Sec*Rate));}
void Ctx::Modal(int M,float SizeUU,float Level,float DecayMul,float PitchMul)
{
	const Material& Q=Mats[M];const float Sc=std::pow(100.f/std::max(4.f,SizeUU),.8f);const float F0=Q.F0*std::min(6.f,std::max(.22f,Sc))*PitchMul*Pitch;
	static const float Bar[6]={1,2.756f,5.404f,8.933f,13.34f,18.64f},Shell[6]={1,1.73f,2.71f,3.86f,5.3f,6.9f},Glas[6]={1,2.32f,4.25f,6.63f,9.38f,12.2f},Plate[6]={1,1.59f,2.14f,2.65f,3.16f,3.6f};
	const float Pos=R.Range(.08f,.5f); // where it was struck
	Rng Body;Body.S=(C.Key*2654435761u)|1u; // the same object keeps its own tuning
	float Sum=0;float Amp[MaxModes];int N=0;const int Want=std::min(Q.Modes,MaxModes);
	for(int i=0;i<Want;i++)
	{
		float Ratio;const float J=Body.Range(.97f,1.03f);
		if(Q.Style<=3&&i<6)Ratio=(Q.Style==0?Bar:Q.Style==1?Shell:Q.Style==2?Glas:Plate)[i];
		else {const float U=(i+Body.Uni())/Want;Ratio=Q.Style==4?std::pow(28.f,U):std::pow(20.f,U)*1.15f;}
		if(Q.Style==3&&(i&1)&&N>0){Ratio=V.Hz[N-1]/F0*(1+.0025f+.004f*Body.Uni());} // brass doublets beat
		const float Hz=F0*Ratio*J;if(Hz<25||Hz>Rate*.44f)continue;
		float D=3.14159f*Hz*Q.Eta+Q.D0;D*=DecayMul*(1+2.2f*Wet)*(1+4.f*Damp);
		const float Rr=std::exp(-D/Rate),W=Tau*Hz/Rate;
		float A=std::pow(1.f/(1.f+Hz/(F0*3.f)),Q.Tilt)*R.Range(.45f,1.f)*(.3f+.7f*std::fabs(std::sin(3.14159f*(i+1)*Pos)));
		V.Hz[N]=Hz;V.A1[N]=2*Rr*std::cos(W);V.A2[N]=-Rr*Rr;V.G[N]=std::sin(W);V.Y1[N]=V.Y2[N]=0;Amp[N]=A;Sum+=A*A;N++;
	}
	const float K=Sum>0?Level*Q.Gain/std::sqrt(Sum):0;for(int i=0;i<N;i++)V.G[i]*=Amp[i]*K;V.NM=N;V.Mat=M;
}
void Ctx::Hit(float At,float Amp,float ContactMs){if(V.NP>=MaxPings)return;Ping& P=V.Pings[V.NP++];P.At=V.Age+Samp(At);P.Len=std::max(2,Samp(ContactMs*.001f));P.Amp=Amp;V.ModeEnergy=1;}
void Ctx::NoiseBurst(float At,float Amp,float Hz,float Q,float Attack,float Sec,float HzEnd,int Mode)
{
	int k=0;float Low=1e9f;for(int i=0;i<V.NoiseCap;i++){if(!V.Noise[i].Live){k=i;Low=-1;break;}if(V.Noise[i].Amp<Low){Low=V.Noise[i].Amp;k=i;}}
	NoiseL& N=V.Noise[k];N=NoiseL();N.Live=true;N.At=V.Age+Samp(At);N.Att=std::max(1,Samp(Attack));N.Amp=Amp;N.Dec=DecPer(Sec*(1+.0f*Wet));N.F=std::min(Hz*Pitch,Rate*.45f);N.Q=std::max(.4f,Q);N.Mode=Mode;
	N.FEnd=HzEnd*Pitch;N.FMul=HzEnd>0?std::pow(HzEnd/Hz,(float)Chunk/std::max(1,Samp(Attack+Sec*.6f))):1;
}
void Ctx::Tone(float At,float Amp,float Hz,float Sec,float HzEnd,float Attack)
{
	int k=-1;for(int i=0;i<MaxTones;i++)if(!V.Tone[i].Live){k=i;break;}if(k<0){float Low=1e9f;for(int i=0;i<MaxTones;i++){const float A=V.Tone[i].Amp*(V.Tone[i].At>V.Age?1.f:V.Tone[i].Env);if(A<Low){Low=A;k=i;}}}
	ToneL& T=V.Tone[k];T=ToneL();T.Live=true;T.At=V.Age+Samp(At);T.Att=std::max(8,Samp(Attack));T.Amp=Amp;T.Dec=DecPer(Sec);T.F=std::min(Hz*Pitch,Rate*.45f);T.FEnd=HzEnd*Pitch;T.FMul=HzEnd>0?std::pow(HzEnd/Hz,(float)Chunk/std::max(1,Samp(Sec*.7f))):1;
}
void Ctx::Bubble(float At,float Amp,float Hz,float Chirp) // Minnaert: rings at its radius, chirps up as it nears the surface
{
	const float H=std::min(Hz,9000.f);const float D=.13f*H+.0072f*std::pow(H,1.5f);const float Sec=6.91f/D;Tone(At,Amp,H,Sec,H*(1+Chirp*D*Sec*.5f),.0006f);
}
void Ctx::Sample(int Group,float At,float Amp,float Step)
{
	if(Group<0||Group>4||!BankN[Group])return;for(auto& G:V.Grain){if(G.D)continue;const int k=(int)(R.Next()%BankN[Group]);G.D=Bank[Group][k];G.Len=BankLen[Group][k];G.Pos=R.Range(0,120.f);G.Step=Step*R.Range(.93f,1.07f);G.Amp=Amp;G.At=V.Age+Samp(At);return;}
}
void Ctx::Impact(int M,float SizeUU,float Strength,float Hardness,float At,float PitchMul)
{
	const Material& Q=Mats[M];const float St=std::min(2.5f,std::max(.01f,Strength));
	if(!V.NM)Modal(M,SizeUU,1.f,1,PitchMul);
	// harder blow -> shorter force pulse -> higher modes; soft gel striker = long pulse, dark; frost = short, bright
	const float Soft=Hardness<1?1.f+(1-Hardness)*5.f:1.f/(1+(Hardness-1)*.8f);
	const float Tc=Q.ContactMs*Soft*std::pow(St/.5f,-.45f)*R.Range(.9f,1.1f);
	const float A=.55f*std::pow(St,.92f);
	Hit(At,A,Tc);if(St>.7f&&R.Uni()<.7f)Hit(At+R.Range(.006f,.022f),A*R.Range(.08f,.22f),Tc*1.3f); // the little second bounce
	const float Nz=Q.Noise*(.35f+.65f*std::min(1.f,Hardness))*std::pow(St,.35f);
	NoiseBurst(At,A*Nz*.55f,std::min(14000.f,Q.NoiseHz*std::pow(St/.5f,.4f)*(.4f+.6f*std::min(1.3f,Hardness))*R.Range(.85f,1.15f)),.7f,.0003f+Tc*.0004f,Q.NoiseSec*(1+.4f*Wet));
	NoiseBurst(At,A*Nz*.20f,Q.NoiseHz*.22f*R.Range(.8f,1.2f),.8f,.001f,Q.NoiseSec*1.8f);
	if(Wet>.25f)NoiseBurst(At,A*Wet*.25f,2600,1.2f,.001f,.05f,900); // wet slap
}

// ---------------------------------------------------------------- reverb: uniform partitioned convolution
struct Cpx{float R,I;};
static void Fft(Cpx* X,int N,bool Inv,const Cpx* Tw)
{
	for(int i=1,j=0;i<N;i++){int Bit=N>>1;for(;j&Bit;Bit>>=1)j^=Bit;j^=Bit;if(i<j)std::swap(X[i],X[j]);}
	for(int Len=2;Len<=N;Len<<=1){const int H=Len>>1,Step=N/Len;for(int i=0;i<N;i+=Len)for(int k=0;k<H;k++){const Cpx W=Tw[k*Step];const float Wi=Inv?-W.I:W.I;Cpx& U=X[i+k];Cpx& Vv=X[i+k+H];const float Tr=Vv.R*W.R-Vv.I*Wi,Ti=Vv.R*Wi+Vv.I*W.R;Vv.R=U.R-Tr;Vv.I=U.I-Ti;U.R+=Tr;U.I+=Ti;}}
}
constexpr int FftN=Block*2, Bins=Block+1;
struct Conv
{
	int Parts=0;std::vector<float> HR[2],HI[2],XR,XI;int Head=0;float Tail[2][Block]={{0}},Prev[Block]={0};int Idle=1<<20;
	void Build(const std::vector<float>& L,const std::vector<float>& R2,const Cpx* Tw)
	{
		Parts=(int)((L.size()+Block-1)/Block);XR.assign((size_t)Parts*Bins,0);XI=XR;
		for(int c=0;c<2;c++){const auto& H=c?R2:L;HR[c].assign((size_t)Parts*Bins,0);HI[c]=HR[c];for(int p=0;p<Parts;p++){Cpx B[FftN]={};for(int i=0;i<Block&&(size_t)(p*Block+i)<H.size();i++)B[i].R=H[(size_t)p*Block+i];Fft(B,FftN,false,Tw);for(int k=0;k<Bins;k++){HR[c][(size_t)p*Bins+k]=B[k].R;HI[c][(size_t)p*Bins+k]=B[k].I;}}}
	}
	void Run(const float* In,float Gain,float* Out,const Cpx* Tw) // adds into interleaved Out
	{
		bool Silent=Gain<1e-4f;if(!Silent){float E=0;for(int i=0;i<Block;i++)E+=In[i]*In[i];Silent=E<1e-12f;}
		Idle=Silent?Idle+1:0;if(Idle>Parts+1)return;
		Cpx B[FftN];for(int i=0;i<Block;i++){B[i]={Prev[i],0};const float S=In[i]*Gain;B[Block+i]={S,0};Prev[i]=S;}
		Fft(B,FftN,false,Tw);Head=(Head+Parts-1)%Parts;for(int k=0;k<Bins;k++){XR[(size_t)Head*Bins+k]=B[k].R;XI[(size_t)Head*Bins+k]=B[k].I;}
		for(int c=0;c<2;c++)
		{
			float AR[Bins]={0},AI[Bins]={0};
			for(int p=0;p<Parts;p++){const int q=(Head+p)%Parts;const float* xr=&XR[(size_t)q*Bins];const float* xi=&XI[(size_t)q*Bins];const float* hr=&HR[c][(size_t)p*Bins];const float* hi=&HI[c][(size_t)p*Bins];for(int k=0;k<Bins;k++){AR[k]+=xr[k]*hr[k]-xi[k]*hi[k];AI[k]+=xr[k]*hi[k]+xi[k]*hr[k];}}
			Cpx Y[FftN];for(int k=0;k<Bins;k++)Y[k]={AR[k],AI[k]};for(int k=1;k<Block;k++)Y[FftN-k]={AR[k],-AI[k]};Fft(Y,FftN,true,Tw);for(int i=0;i<Block;i++)Out[i*2+c]+=Y[Block+i].R/FftN;
		}
	}
};
// made impulse responses: 0 glasshouse (bright, flutter between panes), 1 under the bench (close, damp), 2 inside a pot or can (a tube)
static void MakeIr(int Kind,int Ch,std::vector<float>& H)
{
	Rng R;R.S=1234u+(uint32_t)(Kind*17+Ch*91)*2654435761u;const float Len=Kind==0?.95f:Kind==1?.26f:.30f;H.assign(Samp(Len),0);const float T60=Kind==0?.90f:Kind==1?.22f:.28f;
	float Lp=0,Hp=0;const float A=Kind==0?.85f:Kind==1?.22f:.5f;
	for(size_t i=0;i<H.size();i++){const float t=(float)i/Rate;float N=R.Bi()*std::exp(-6.91f*t/T60);Lp+=A*(N-Lp);const float Y=Lp-Hp;Hp+=.012f*(Lp-Hp);const float Pre=Kind==0?.012f:.002f;H[i]=t<Pre?0:Y*std::min(1.f,(t-Pre)/.008f)*(Kind==2?.25f:.5f);}
	if(Kind==0){for(int k=1;k<14;k++){const int At=Samp(.0107f*k+(Ch?.0009f:0))+Samp(.004f);if(At<(int)H.size())H[At]+=(k&1?.9f:-.75f)*std::pow(.78f,(float)k);}} // flutter
	if(Kind==1){const float E[6]={.0021f,.0034f,.0057f,.0079f,.0121f,.0163f};for(int k=0;k<6;k++)H[Samp(E[k]+(Ch?.0004f:0))]+=(k&1?-.6f:.7f)*std::pow(.8f,(float)k);}
	if(Kind==2){const int P=Samp(1.f/(Ch?431.f:419.f));float G=1;for(int At=P;At<(int)H.size();At+=P){G*=.9f;H[At]+=((At/P)&1?-G:G)*.8f;}}
	float E=0;for(float v:H)E+=v*v;const float K=E>0?1.f/std::sqrt(E):0;for(float& v:H)v*=K;
}

// ---------------------------------------------------------------- engine
struct Engine::Impl
{
	static constexpr int QN=2048; Cmd Q[QN]; std::atomic<uint32_t> Wr{0},Rd{0}; std::atomic<unsigned> Dropped{0},Stolen{0};
	Voice V[MaxVoices]; uint32_t Seed=0x1234567u; int Peak=0; std::atomic<int> Live{0}; std::atomic<float> DuckOut{0};
	float LX=0,LY=0,LZ=0,RX=0,RY=1,RZ=0,SB=0,ST=0,SBs=0,STs=0; bool HasListener=false; float ExtDuck=0,DuckEnv=0;
	float Master=1.f,RvAmt=1.f;
	Cpx Tw[FftN]; Conv Rv[3];
	unsigned* Taps=nullptr; int TapMax=0; int* TapN=nullptr; unsigned Now=0;
	void Onset(int Into){if(Taps&&*TapN<TapMax)Taps[(*TapN)++]=Now+Into+Look;} // Look: the limiter's delay
	float Ring[Block*2]={0}; int RingAt=Block; // output fifo so callers may ask for any size
	// limiter
	static constexpr int Look=128; float Dly[Look*2]={0}; float MinQ[Look]; float Avg[Look]; int Li=0; float Rel=1; float AvgSum=Look;
	std::vector<int16_t> BankData; const int16_t* Bank[5][8]={{nullptr}}; int BankLen[5][8]={{0}}; int BankN[5]={0};
	Cmd Gelc; bool HasGel=false; int GelAge=1<<30;
	// the body's own continuous voice state
	float GSize=1,GSpeed=0,GTouch=0,GWet=0,GStretch=0,GStretchPrev=0,GWob=0,GRolled=0,GSquelch=0,GSlosh=0; Voice GV; int GSurf=-1; uint32_t GKey=1; Voice RollA; Voice RollB; bool UseB=false; int SqueezeGap=0,PeelGap=0;
	Impl()
	{
		for(int i=0;i<FftN;i++)Tw[i]={std::cos(Tau*i/FftN),-std::sin(Tau*i/FftN)};
		for(int k=0;k<3;k++){std::vector<float>L,R2;MakeIr(k,0,L);MakeIr(k,1,R2);Rv[k].Build(L,R2,Tw);}
		for(int i=0;i<Look;i++){MinQ[i]=1;Avg[i]=1;}
	}
	Ctx MakeCtx(Voice& Vc,const Cmd& C)
	{
		Ctx X{Vc,Vc.R,C,C.P[3],std::max(4.f,C.P[4]),std::min(1.f,std::max(0.f,C.P[5])),std::min(1.f,std::max(0.f,C.P[6])),C.P[8]>0?C.P[8]:1.f,C.P[9],C.P[10],C.Mat,{{nullptr}},{{0}},{0}};
		std::memcpy(X.Bank,Bank,sizeof(Bank));std::memcpy(X.BankLen,BankLen,sizeof(BankLen));std::memcpy(X.BankN,BankN,sizeof(BankN));return X;
	}
	float Weight(const Voice& Vc) const
	{
		float E=0;for(int i=0;i<Vc.NM;i++)E+=std::fabs(Vc.Y1[i]);for(const auto& T:Vc.Tone)if(T.Live)E+=T.Amp*(T.At>Vc.Age?1:T.Env);for(const auto& N:Vc.Noise)if(N.Live)E+=N.Amp*(N.At>Vc.Age?1:N.Env);for(int i=0;i<Vc.NP;i++)if(Vc.Pings[i].At+Vc.Pings[i].Len>Vc.Age)E+=Vc.Pings[i].Amp;if(Vc.Gen!=GenNone)E+=Vc.Level;
		return Vc.Pri*(E+.02f)*std::max(.02f,Vc.GL+Vc.GR+(Vc.First?1.f:0.f))/(1+Vc.Age/(float)Rate);
	}
	Voice& Alloc(float Pri)
	{
		for(auto& Vc:V)if(!Vc.On)return Vc;int k=0;float Low=1e30f;for(int i=0;i<MaxVoices;i++){const float W=Weight(V[i]);if(W<Low){Low=W;k=i;}}Stolen++;return V[k];
	}
	void Init(Voice& Vc){const uint32_t S=Seed=Seed*1664525u+1013904223u;Vc=Voice();Vc.R.S=S|1u;Vc.On=true;}
	void Apply(const Cmd& C)
	{
		if(C.Type==CmdListener){LX=C.P[0];LY=C.P[1];LZ=C.P[2];RX=C.P[3];RY=C.P[4];RZ=C.P[5];SB=C.P[6];ST=C.P[7];if(!HasListener){SBs=SB;STs=ST;}HasListener=true;return;}
		if(C.Type==CmdDuck){ExtDuck=C.P[0];return;}
		if(C.Type==CmdGel){Gelc=C;HasGel=true;GelAge=0;return;}
		if(C.Fam<0||C.Fam>=FamilyCount)return;const Family& F=Families[C.Fam];
		if(F.Gen!=GenNone)
		{
			for(auto& Vc:V)if(Vc.On&&Vc.Gen==F.Gen&&Vc.Fam==C.Fam&&Vc.Key==C.Key){Vc.LevelGoal=std::min(1.2f,C.P[3]);Vc.RateGoal=C.P[9]>0?C.P[9]:1;Vc.Hold=.35f;Vc.X=C.P[0];Vc.Y=C.P[1];Vc.Z=C.P[2];Vc.Occ=C.P[7];return;}
			if(C.P[3]<=0)return;
		}
		Voice& Vc=Alloc(F.Pri);Init(Vc);Vc.Fam=C.Fam;Vc.Key=C.Key;Vc.Pri=F.Pri;Vc.Ambient=F.Ambient;Vc.Trim=F.Trim;Vc.Gen=F.Gen;Vc.Placed=true;Vc.X=C.P[0];Vc.Y=C.P[1];Vc.Z=C.P[2];Vc.Wet=C.P[5];Vc.Damp=C.P[6];Vc.Occ=C.P[7];Vc.Size=std::max(4.f,C.P[4]);Vc.Mat=C.Mat;
		if(F.Gen!=GenNone){Vc.LevelGoal=std::min(1.2f,C.P[3]);Vc.Level=0;Vc.GenRate=Vc.RateGoal=C.P[9]>0?C.P[9]:1;Vc.Hold=C.Key?.35f:2.2f;}
		Ctx X=MakeCtx(Vc,C);F.Fn(X);
	}
	// spatial gains and filter; smoothed per chunk
	void Space(Voice& Vc,float& TL,float& TR,float& TS,float& TLp)
	{
		if(!Vc.Placed||!HasListener){TL=TR=.707f*Vc.Trim;TS=.08f*Vc.Trim;TLp=1;return;}
		const float dx=Vc.X-LX,dy=Vc.Y-LY,dz=Vc.Z-LZ,D=std::sqrt(dx*dx+dy*dy+dz*dz)+1e-3f;
		float Gd=D<=300?1.f:std::pow(300.f/D,.85f);const float U=std::min(1.f,std::max(0.f,(D-3000.f)/1500.f));Gd*=1-U*U*(3-2*U);
		const float Pan=std::max(-1.f,std::min(1.f,(dx*RX+dy*RY+dz*RZ)/std::max(D,250.f)))*.8f;const float A=(Pan+1)*.25f*3.14159265f;
		const float Occ=Vc.Occ;const float G=Gd*(1-.55f*Occ)*Vc.Trim;TL=std::cos(A)*G;TR=std::sin(A)*G;TS=std::sqrt(Gd)*(.10f+.10f*std::min(1.f,D/2000.f))*(1-U)*Vc.Trim*(1-.3f*Occ);
		float Hz=18000.f*std::pow(std::max(1.f,D/300.f),-.9f);if(Occ>0)Hz=std::min(Hz,18000.f*std::pow(.06f,Occ));TLp=Hz>=17000?1.f:1.f-std::exp(-Tau*Hz/Rate);
	}
	bool RenderVoice(Voice& Vc,float* Mono) // one chunk; false when it has finished
	{
		float X[Chunk]={0};bool Busy=false;
		if(Vc.Gen!=GenNone)
		{
			if(Vc.Key||Vc.Hold>0)Vc.Hold-=(float)Chunk/Rate;const float Goal=Vc.Hold>0?Vc.LevelGoal:0;Vc.Level+=(Goal-Vc.Level)*(Goal>Vc.Level?.02f:.012f);Vc.GenRate+=(Vc.RateGoal-Vc.GenRate)*.03f;
			if(Vc.Level>.002f||Goal>0){GenTick(Vc,Chunk);Busy=true;}else{for(auto& N:Vc.Noise)if(N.Dec>=1)N.Live=false;for(auto& T:Vc.Tone)if(T.Dec>=1)T.Live=false;}
		}
		int Keep=0;for(int i=0;i<Vc.NP;i++){const Ping P=Vc.Pings[i];if(P.At+P.Len<=Vc.Age)continue;Vc.Pings[Keep++]=P;Busy=true;if(P.At>=Vc.Age&&P.At<Vc.Age+Chunk)Onset(P.At-Vc.Age);const int From=std::max(0,P.At-Vc.Age),To=std::min(Chunk,P.At+P.Len-Vc.Age);for(int n=From;n<To;n++){const float u=(Vc.Age+n-P.At+.5f)/P.Len;X[n]+=P.Amp*(1-std::cos(Tau*u))/P.Len;}}Vc.NP=Keep;
		if(Vc.NM&&(Vc.ModeEnergy>1e-6f||Keep))
		{
			const int M=(Vc.NM+7)&~7;for(int i=Vc.NM;i<M&&i<MaxModes;i++){Vc.A1[i]=Vc.A2[i]=Vc.G[i]=Vc.Y1[i]=Vc.Y2[i]=0;}
			for(int n=0;n<Chunk;n++){const float In=X[n];float Sum=0;for(int i=0;i<M;i++){const float Y=Vc.A1[i]*Vc.Y1[i]+Vc.A2[i]*Vc.Y2[i]+Vc.G[i]*In;Vc.Y2[i]=Vc.Y1[i];Vc.Y1[i]=Y;Sum+=Y;}Mono[n]+=Sum;}
			float E=0;for(int i=0;i<M;i++){const float e=std::fabs(Vc.Y1[i])+std::fabs(Vc.Y2[i]);if(e<1e-9f)Vc.Y1[i]=Vc.Y2[i]=0;E+=e;}Vc.ModeEnergy=E;if(E>2e-5f)Busy=true;
		}
		for(auto& N:Vc.Noise)
		{
			if(!N.Live)continue;Busy=true;if(N.At>=Vc.Age+Chunk)continue;
			if(N.Att<Rate/300&&N.Dec<1&&N.At>=Vc.Age)Onset(N.At-Vc.Age);
			const float g=std::tan(3.14159265f*std::min(N.F,Rate*.45f)/Rate),k=1.f/N.Q,a1=1.f/(1+g*(g+k)),a2=g*a1,a3=g*a2;
			for(int n=0;n<Chunk;n++){const int t=Vc.Age+n-N.At;if(t<0)continue;if(t<N.Att)N.Env=(t+1.f)/N.Att;else N.Env*=N.Dec;
				const float v0=Vc.R.Bi(),v3=v0-N.S2,v1=a1*N.S1+a2*v3,v2=N.S2+a2*N.S1+a3*v3;N.S1=2*v1-N.S1;N.S2=2*v2-N.S2;
				const float Y=N.Mode==0?v2:N.Mode==1?v1*k*1.6f:v0-k*v1-v2;Mono[n]+=Y*N.Env*N.Amp;}
			N.F*=N.FMul;if(N.FEnd>0&&(N.FMul>1?N.F>N.FEnd:N.F<N.FEnd)){N.F=N.FEnd;N.FMul=1;}if(Vc.Age-N.At>N.Att&&N.Env<2e-4f)N.Live=false;
		}
		for(auto& T:Vc.Tone)
		{
			if(!T.Live)continue;Busy=true;if(T.At>=Vc.Age+Chunk)continue;
			if(T.Att<Rate/300&&T.Dec<1&&T.At>=Vc.Age)Onset(T.At-Vc.Age);
			const float W=Tau*std::min(T.F,Rate*.45f)/Rate,cw=std::cos(W),sw=std::sin(W);
			for(int n=0;n<Chunk;n++){const int t=Vc.Age+n-T.At;if(t<0)continue;if(t<T.Att)T.Env=(t+1.f)/T.Att;else T.Env*=T.Dec;const float c=T.C*cw-T.S*sw;T.S=T.S*cw+T.C*sw;T.C=c;Mono[n]+=T.S*T.Env*T.Amp;}
			const float Fix=1.5f-.5f*(T.C*T.C+T.S*T.S);T.C*=Fix;T.S*=Fix;T.F*=T.FMul;if(T.FEnd>0&&(T.FMul>1?T.F>T.FEnd:T.F<T.FEnd)){T.F=T.FEnd;T.FMul=1;}if(Vc.Age-T.At>T.Att&&T.Env<3e-4f)T.Live=false;
		}
		for(auto& Gr:Vc.Grain)
		{
			if(!Gr.D)continue;Busy=true;for(int n=0;n<Chunk;n++){if(Vc.Age+n<Gr.At)continue;const int i=(int)Gr.Pos;if(i+1>=Gr.Len){Gr.D=nullptr;break;}const float f=Gr.Pos-i;const float Edge=std::min(1.f,std::min((Gr.Pos)/96.f,(Gr.Len-Gr.Pos)/960.f));Mono[n]+=(Gr.D[i]*(1-f)+Gr.D[i+1]*f)*(1.f/32768.f)*Gr.Amp*std::max(0.f,Edge);Gr.Pos+=Gr.Step;}
		}
		Vc.Age+=Chunk;return Busy;
	}
	void Mix(Voice& Vc,float* Dry,float* Send,float DuckGain)
	{
		const unsigned Start_=Now;bool Alive=true;float TL,TR,TS,TLp;
		for(int c=0;c<Block/Chunk;c++)
		{
			float M[Chunk]={0};Alive=RenderVoice(Vc,M);Space(Vc,TL,TR,TS,TLp);if(Vc.Ambient){TL*=DuckGain;TR*=DuckGain;TS*=DuckGain;}
			if(Vc.First){Vc.GL=TL;Vc.GR=TR;Vc.Send=TS;Vc.Lp=TLp;Vc.First=false;}
			const float dL=(TL-Vc.GL)/Chunk,dR=(TR-Vc.GR)/Chunk,dS=(TS-Vc.Send)/Chunk,dP=(TLp-Vc.Lp)/Chunk;
			for(int n=0;n<Chunk;n++){Vc.GL+=dL;Vc.GR+=dR;Vc.Send+=dS;Vc.Lp+=dP;Vc.L1+=Vc.Lp*(M[n]-Vc.L1);Vc.L2+=Vc.Lp*(Vc.L1-Vc.L2);const float Y=Vc.L2;const int k=c*Chunk+n;Dry[k*2]+=Y*Vc.GL;Dry[k*2+1]+=Y*Vc.GR;Send[k]+=Y*Vc.Send;}
			if(!Alive)break;
			Now+=Chunk;
		}
		Now=Start_;if(!Alive)Vc.On=false;
	}
	// the gel itself: rolling contact on whatever is under it, the lap of each turn, press, peel, wobble, slosh
	Voice GC,GE; float Lap=0; int BodyInit=0;
	static void Held(NoiseL& N,float Amp,float Hz,float Q,int Mode){if(!N.Live){N=NoiseL();N.Live=true;N.At=0;N.Att=1;N.Dec=1;N.Env=1;}N.Amp+=(Amp-N.Amp)*.25f;N.F+=(Hz-N.F)*.2f;N.Q=Q;N.Mode=Mode;N.FMul=1;}
	void Body(float* Dry,float* Send)
	{
		if(!BodyInit){BodyInit=1;Init(RollA);Init(RollB);Init(GC);Init(GE);for(Voice* P:{&RollA,&RollB,&GC,&GE}){P->Placed=true;P->Trim=1;}}
		if(!HasGel)return;GelAge+=Block;const bool Live_=GelAge<Rate/4;const float* p=Gelc.P;
		const float S=std::max(.3f,p[3]),Speed=Live_?p[4]:0,Touch=Live_?p[5]:0,Rel_=Live_?p[6]:0,Gain=Live_?p[7]:0,Wet=p[8],Stretch=p[9],Omega=p[10],Accel=Live_?p[11]:0,Melt=p[12],Frost=p[13],SurfSize=p[14]>0?p[14]:400;
		GSize+=(S-GSize)*.1f;GSpeed+=(Speed-GSpeed)*.15f;GTouch+=((Touch>0?1.f:0.f)-GTouch)*(Touch>0?.5f:.12f);GWet+=(Wet-GWet)*.1f;
		for(Voice* P:{&RollA,&RollB,&GC,&GE}){P->On=true;P->X=p[0];P->Y=p[1];P->Z=p[2];}
		const int Mat=std::max(0,std::min((int)NumMat-1,Gelc.Mat));
		if(Gelc.Key!=GKey||Mat!=GSurf){GKey=Gelc.Key;GSurf=Mat;UseB=!UseB;Voice& N=UseB?RollB:RollA;N.NM=0;Cmd C=Gelc;C.P[5]=GWet;C.P[6]=0;C.P[8]=1;Ctx X=MakeCtx(N,C);X.Modal(Mat,SurfSize,1.f,1.6f);}
		Voice& R_=UseB?RollB:RollA;Voice& Old=UseB?RollA:RollB;for(auto& N:Old.Noise)if(N.Live&&N.Dec>=1){N.Amp*=.8f;if(N.Amp<1e-4f)N.Live=false;}
		const float Move=std::min(1.3f,GSpeed/800.f)*GTouch,Heavy=std::pow(GSize,.55f),Dt=(float)Block/Rate;
		// surface grain: rate from speed over the spacing of its texture
		static const float Space_[NumMat]={14,9,26,38,30,24,7,11,9,6,14,18,10,16,12,20};static const float Rough[NumMat]={.6f,.9f,.3f,.2f,.35f,.45f,1.f,.8f,1.f,1.f,.55f,.5f,.8f,.5f,.4f,.3f};
		Ctx E=MakeCtx(GE,Gelc);E.Wet=GWet;E.Damp=0;E.Pitch=1;
		if(Move>.015f)
		{
			Ctx X=MakeCtx(R_,Gelc);X.Pitch=1;const float Rate_=std::min(420.f,GSpeed/Space_[Mat]);R_.Acc+=Rate_*Dt;
			while(R_.Acc>=1&&R_.NP<MaxPings-2){R_.Acc-=1;const float Jit=R_.R.Uni()*Dt;const float Amp=.020f*std::pow(Move,.8f)*Heavy*(.2f+R_.R.Exp()*.6f)*(.35f+Rough[Mat])*(1+2.6f*Frost);X.Hit(Jit,Amp,Mats[Mat].ContactMs*(Frost>.5f?1.f:3.2f*std::sqrt(GSize))*R_.R.Range(.7f,1.5f));}
		}
		Held(R_.Noise[0],.028f*std::pow(Move,1.3f)*Heavy*(.3f+Rough[Mat])*(1-.6f*GWet),std::min(9000.f,Mats[Mat].NoiseHz*(.45f+.5f*Move)/std::pow(GSize,.25f)),.8f,1);
		Held(R_.Noise[1],.050f*Move*Heavy*(1-Frost)*(.6f+GWet+Melt),(260+340*Move)/std::pow(GSize,.45f),1.1f,0); // the soft belly dragging
		// each turn of the body laps once: a wet slap and a couple of bubbles
		if(Move>.05f&&Frost<.5f){GRolled+=GSpeed*Dt;const float Turn=6.283f*50*GSize*.5f;if(GRolled>=Turn){GRolled-=Turn*E.R.Range(.85f,1.15f);const float A=.07f*std::pow(Move,.7f)*Heavy*(1+.6f*Melt);E.NoiseBurst(0,A,E.R.Range(600,1100)/std::pow(GSize,.7f),1.6f,.012f,.055f*std::pow(GSize,.3f),E.R.Range(250,420)/std::pow(GSize,.6f));const int Nn=1+(int)E.R.Range(0,3);for(int k=0;k<Nn;k++)E.Bubble(E.R.Range(0,.05f),A*.35f*E.R.Range(.3f,1),E.R.Range(700,2600)/std::pow(GSize,.75f));}}
		SqueezeGap-=Block;PeelGap-=Block;
		if(Frost<.5f&&Gain>.10f&&SqueezeGap<=0){SqueezeGap=Rate/11;const float A=.16f*std::min(1.f,Gain*2.5f)*Heavy;E.NoiseBurst(0,A,E.R.Range(520,900)/std::pow(GSize,.6f),2.6f,.018f,.085f*std::pow(GSize,.35f),E.R.Range(180,300)/std::pow(GSize,.6f));E.Tone(0,A*.45f,150/std::pow(GSize,.7f),.07f*std::sqrt(GSize),70/std::pow(GSize,.7f),.006f);}
		if(Frost<.5f&&Rel_>.08f&&PeelGap<=0){PeelGap=Rate/10;const int Nn=3+(int)(Rel_*18);const float A=.07f*std::min(1.f,Rel_*3)*Heavy;for(int k=0;k<std::min(Nn,14);k++)E.Bubble(E.R.Uni()*.085f,A*E.R.Range(.25f,1),E.R.Range(900,4200)/std::pow(GSize,.7f),.14f);E.NoiseBurst(0,A*.8f,600/std::pow(GSize,.5f),3.5f,.03f,.06f,E.R.Range(1600,2600)/std::pow(GSize,.5f));}
		// wobble: the body's own oscillation, loud only when the shape is changing
		const float dS=std::fabs(Stretch-GStretchPrev);GStretchPrev=Stretch;GWob=std::max(GWob*.93f,std::min(1.f,std::max(0.f,dS-.006f)*5.f+std::max(0.f,std::fabs(Omega)-9.f)*.01f));
		{
			ToneL& T=GC.Tone[0];if(!T.Live){T=ToneL();T.Live=true;T.Att=1;T.Dec=1;T.Env=1;T.FMul=1;}const float F0=105.f/std::pow(GSize,.65f);T.F+=(F0*(1+.5f*(Stretch-1))-T.F)*.3f;T.Amp+=(.10f*GWob*Heavy*(1-Frost)-T.Amp)*.2f;
			ToneL& T2=GC.Tone[1];if(!T2.Live){T2=T;T2.Amp=0;T2.C=1;T2.S=0;}T2.F=T.F*2.31f;T2.Amp=T.Amp*.3f;
			Held(GC.Noise[0],GSize>1.3f?.045f*std::min(1.f,Accel/3000.f)*std::min(2.f,GSize-1.3f)*(1-Frost):0,420/std::pow(GSize,.3f),1.3f,1);
			if(GSize>1.5f&&Accel>900&&E.R.Uni()<Dt*14*(1-Frost))E.Bubble(0,.02f*GSize,E.R.Range(220,700)/std::pow(GSize,.5f),.2f);
		}
		for(Voice* P:{&RollA,&RollB,&GC,&GE}){P->Ambient=false;P->Trim=1.4f;Mix(*P,Dry,Send,1.f);P->On=true;}
	}
	void RenderBlock(float* Out)
	{
		uint32_t r=Rd.load(std::memory_order_relaxed);const uint32_t w=Wr.load(std::memory_order_acquire);while(r!=w){Apply(Q[r%QN]);r++;}Rd.store(r,std::memory_order_release);
		float Dry[Block*2]={0},Send[Block]={0};
		// big events push the ambience back
		float Big=0;for(auto& Vc:V)if(Vc.On&&!Vc.Ambient&&Vc.Pri>=2&&Vc.Age<Rate/2)Big=std::max(Big,std::min(1.f,(Vc.GL+Vc.GR)*(Vc.Pri-1)*.5f));
		const float Want=std::max(Big,ExtDuck);DuckEnv+=(Want-DuckEnv)*(Want>DuckEnv?.3f:.02f);DuckOut.store(DuckEnv);const float Dg=1-.5f*DuckEnv;
		int Count=0;for(auto& Vc:V)if(Vc.On){Mix(Vc,Dry,Send,Dg);Count++;}
		Body(Dry,Send);
		Now+=Block;
		Live.store(Count);Peak=std::max(Peak,Count);
		SBs+=(SB-SBs)*.05f;STs+=(ST-STs)*.05f;const float Gl=std::max(0.f,1-SBs-STs);
		float Out2[Block*2];std::memcpy(Out2,Dry,sizeof(Dry));
		Rv[0].Run(Send,Gl*.9f*RvAmt,Out2,Tw);Rv[1].Run(Send,SBs*1.3f*RvAmt,Out2,Tw);Rv[2].Run(Send,STs*1.4f*RvAmt,Out2,Tw);
		// look-ahead limiter: gain reaches its target before the peak does
		for(int n=0;n<Block;n++)
		{
			const float L=Out2[n*2]*Master,R2=Out2[n*2+1]*Master;float Pk=std::max(std::fabs(L),std::fabs(R2));if(!(Pk<1e6f))Pk=0;
			const float Need=Pk>.84f?.84f/Pk:1.f;MinQ[Li]=Need;float Mn=1;for(int k=0;k<Look;k++)Mn=std::min(Mn,MinQ[k]);
			Rel=Mn<Rel?Mn:Rel+(Mn-Rel)*.00025f;AvgSum+=Rel-Avg[Li];Avg[Li]=Rel;const float G=AvgSum/Look;
			const float OL=Dly[Li*2],OR=Dly[Li*2+1];Dly[Li*2]=std::isfinite(L)?L:0;Dly[Li*2+1]=std::isfinite(R2)?R2:0;Li=(Li+1)%Look;if(Li==0){float S=0;for(int k=0;k<Look;k++)S+=Avg[k];AvgSum=S;}
			Out[n*2]=std::max(-.89f,std::min(.89f,OL*G));Out[n*2+1]=std::max(-.89f,std::min(.89f,OR*G));
		}
	}
};
Engine::Engine():I(new Impl){}
Engine::~Engine(){delete I;}
bool Engine::Push(const Cmd& C)
{
	const uint32_t w=I->Wr.load(std::memory_order_relaxed),r=I->Rd.load(std::memory_order_acquire);if(w-r>=Impl::QN){I->Dropped++;return false;}
	Cmd D=C;for(float& p:D.P)if(!std::isfinite(p))p=0;I->Q[w%Impl::QN]=D;I->Wr.store(w+1,std::memory_order_release);return true;
}
void Engine::Render(float* Out,int Frames)
{
	int n=0;while(n<Frames){if(I->RingAt>=Block){I->RenderBlock(I->Ring);I->RingAt=0;}const int k=std::min(Frames-n,Block-I->RingAt);std::memcpy(Out+n*2,I->Ring+I->RingAt*2,sizeof(float)*2*k);n+=k;I->RingAt+=k;}
}
float Engine::Duck() const{return I->DuckOut.load();}
void Engine::TapOnsets(unsigned* Out,int Max,int* Count){I->Taps=Out;I->TapMax=Max;I->TapN=Count;*Count=0;}
Stats Engine::GetStats() const{Stats S;S.Voices=I->Live.load();S.Peak=I->Peak;S.Dropped=I->Dropped.load();S.Stolen=I->Stolen.load();return S;}
void Engine::SetGain(float G){I->Master=G;}
void Engine::SetReverb(float A){I->RvAmt=A;}
int FormatCmd(const Cmd& C,double T,char* Out,size_t N)
{
	int k=std::snprintf(Out,N,"%.4f %d %s %s %u",T,C.Type,C.Fam>=0?FamilyName(C.Fam):"-",MatName(C.Mat),C.Key);for(int i=0;i<15&&k>0&&(size_t)k<N;i++)k+=std::snprintf(Out+k,N-k," %.4g",C.P[i]);return k;
}
bool ParseCmd(const char* Line,double& T,Cmd& C)
{
	char F[64],M[32];int Type=0,Used=0;unsigned Key=0;if(std::sscanf(Line,"%lf %d %63s %31s %u%n",&T,&Type,F,M,&Key,&Used)!=5)return false;C=Cmd();C.Type=Type;C.Fam=FamilyId(F);C.Mat=std::max(0,MatFromName(M));C.Key=Key;
	const char* p=Line+Used;for(int i=0;i<15;i++){char* e=nullptr;const float v=std::strtof(p,&e);if(e==p)break;C.P[i]=v;p=e;}return true;
}
bool Engine::LoadBank(const void* Data,size_t Bytes)
{
	// "UGWB" | count | {group, samples}[count] | int16 data
	if(Bytes<8||std::memcmp(Data,"UGWB",4))return false;const uint32_t* H=(const uint32_t*)Data;const uint32_t N=H[1];if(N>40||Bytes<8+N*8)return false;size_t Total=0;for(uint32_t k=0;k<N;k++)Total+=H[3+k*2];if(Bytes<8+N*8+Total*2)return false;
	I->BankData.assign((const int16_t*)((const char*)Data+8+N*8),(const int16_t*)((const char*)Data+8+N*8)+Total);size_t At=0;for(uint32_t k=0;k<N;k++){const uint32_t G=H[2+k*2],Len=H[3+k*2];if(G<5&&I->BankN[G]<8){I->Bank[G][I->BankN[G]]=I->BankData.data()+At;I->BankLen[G][I->BankN[G]]=(int)Len;I->BankN[G]++;}At+=Len;}
	return true;
}
}
