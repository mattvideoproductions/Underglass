// One recipe per family, each built from the same few physical pieces: struck modal bodies, force pulses, noise, bubbles.
// Every number is drawn fresh, so no two calls give the same samples.
#include "VoxCore.h"
namespace Vox
{
namespace Rcp
{
static float U(Ctx& X,float A,float B){return X.R.Range(A,B);}
static float Str(Ctx& X){return std::max(.03f,X.S);}
// ---- struck things
template<int M> static void Thud(Ctx& X){X.Impact(M,X.Size,Str(X),X.Hard);}
static void ThudMetal(Ctx& X){X.Impact(X.Mat==Tin?Tin:Brass,X.Size,Str(X),X.Hard);}
static void Shards(Ctx& X,int M,int N,float Spread,float Level,float SizeScale)
{
	// the first crack, then pieces landing
	X.Impact(M,X.Size,1.1f*Str(X),1.3f);X.NoiseBurst(0,.5f*Str(X),Mats[M].NoiseHz*1.3f,.6f,.0002f,.018f);X.NoiseBurst(.004f,.22f*Str(X),Mats[M].NoiseHz*.5f,.5f,.002f,.09f);
	const float F=std::min(5200.f,Mats[M].F0*std::pow(100.f/std::max(12.f,X.Size*SizeScale),.55f));
	for(int i=0;i<N;i++){const float t=.02f+X.R.Exp()*Spread*.35f;if(t>Spread*1.6f)continue;const float A=Level*Str(X)*std::exp(-t/Spread)*U(X,.25f,1);const float H=F*U(X,.7f,2.6f);
		X.Tone(t,A,H,std::min(.6f,6.91f/(3.14f*H*Mats[M].Eta+12)),0,.0002f);X.Tone(t,A*.55f,H*U(X,1.7f,2.9f),std::min(.35f,6.91f/(9.4f*H*Mats[M].Eta+20)),0,.0002f);if(i<12)X.Hit(t,A*.5f,Mats[M].ContactMs);
		if(i%3==0)X.NoiseBurst(t,A*.9f,Mats[M].NoiseHz,1.2f,.0002f,.006f);}
}
static void BreakClay(Ctx& X){Shards(X,Clay,30,.42f,.16f,.45f);}
static void BreakGlass(Ctx& X){Shards(X,Glass,40,.6f,.12f,.3f);X.NoiseBurst(0,.2f*Str(X),9000,.8f,.001f,.25f,0,2);}
static void BreakCeramic(Ctx& X){Shards(X,Ceramic,26,.45f,.14f,.4f);}
static void BreakGeneric(Ctx& X){Shards(X,X.Mat,22,.35f,.14f,.45f);}
// a book or a packet: a low flat thud of the stack, the slap of the top leaf, then it settles
static void ThudPaper(Ctx& X){const float S=Str(X);X.Impact(Paper,X.Size,S,X.Hard);X.Tone(0,.18f*S,U(X,105,135)*std::pow(100/std::max(20.f,X.Size),.3f),.07f,70,.003f);X.NoiseBurst(U(X,.012f,.02f),.20f*S,U(X,850,1300),1.1f,.004f,.035f);X.NoiseBurst(U(X,.05f,.08f),.09f*S,U(X,1500,2300),.9f,.02f,.13f);X.NoiseBurst(U(X,.11f,.15f),.04f*S,U(X,900,1500),1.f,.02f,.1f);}
// a leaf: nearly no weight, a crisp skin that rattles
static void ThudLeaf(Ctx& X){const float S=Str(X);X.Impact(Leaf,X.Size,S*.8f,X.Hard);for(int i=0;i<7;i++){const float t=X.R.Exp()*.035f;X.NoiseBurst(t,.11f*S*U(X,.3f,1),U(X,4200,9000),2.4f,.0002f,.006f);}}
static void MarbleClick(Ctx& X){X.Impact(Glass,std::min(X.Size,22.f),Str(X)*.8f,1.7f,0,1.6f);}
static void Domino(Ctx& X){X.Impact(Wood,std::min(X.Size,45.f),Str(X),1.2f);X.Impact(Wood,std::min(X.Size,45.f),Str(X)*.3f,1.2f,U(X,.028f,.05f));}
// ---- the body
static void Splat(Ctx& X)
{
	const float S=Str(X),Z=std::max(.3f,X.Size/50.f); // Size arrives as the body's radius
	if(X.Hard>1.5f){X.Impact(Ice,X.Size*1.4f,S,1.8f);X.Impact(X.Mat,220,S*.7f,1.4f,.001f);X.NoiseBurst(0,.2f*S,7000,.8f,.0003f,.03f);return;}
	const float P=std::pow(Z,-.8f),A=std::pow(S,.85f);
	X.Tone(0,.55f*A*std::pow(Z,.45f),170*P*U(X,.9f,1.1f),.11f*std::pow(Z,.45f),52*P,.003f);                       // body thump
	X.Tone(.002f,.20f*A,340*P*U(X,.85f,1.2f),.055f,140*P,.002f);
	X.NoiseBurst(0,.62f*A,1750*std::pow(Z,-.75f)*U(X,.8f,1.25f),.75f,.0015f,.045f*std::pow(Z,.35f),600*std::pow(Z,-.7f));   // the wet slap
	X.NoiseBurst(U(X,.012f,.03f),.34f*A,U(X,800,1250)*std::pow(Z,-.7f),2.8f,.014f,.14f*std::pow(Z,.3f),U(X,230,380)*std::pow(Z,-.6f));    // squelch closing
	const int N=4+(int)(std::min(1.3f,S)*14);for(int i=0;i<N;i++){const float t=.035f+X.R.Exp()*.09f;X.Bubble(t,.085f*A*U(X,.2f,1)*std::exp(-t*3),U(X,1000,3800)*std::pow(Z,-.75f),.14f);} // flung droplets landing
	const int G=Z>2.6f||S>1.1f?2:S>.45f?1:0;X.Sample(G,0,.55f*A*std::pow(Z,.2f),std::pow(Z,-.42f)*U(X,.9f,1.1f));
	X.Impact(X.Mat,240,S*.35f,.12f,.001f); // what it landed on answers, dully
}
static void Jump(Ctx& X)
{
	const float Z=std::max(.3f,X.Size/50.f),P=std::pow(Z,-.7f),A=.3f+.4f*std::min(1.f,Str(X));
	X.Tone(0,.28f*A,88*P*U(X,.9f,1.1f),.10f*std::sqrt(Z),190*P,.012f);X.NoiseBurst(0,.30f*A,430*P*U(X,.85f,1.2f),3.f,.02f,.07f,1500*P);
	for(int i=0;i<9;i++)X.Bubble(.02f+X.R.Uni()*.09f,.07f*A*U(X,.3f,1),U(X,800,3200)*P,.18f);X.Sample(3,0,.30f*A,std::pow(Z,-.35f));
}
static void Launch(Ctx& X){Jump(X);const float Z=std::max(.3f,X.Size/50.f);X.Tone(0,.12f,260/std::pow(Z,.6f),.16f,900/std::pow(Z,.6f),.04f);X.NoiseBurst(.02f,.14f,500,1.4f,.05f,.22f,2400);}
static void Peel(Ctx& X){const float Z=std::max(.3f,X.Size/50.f),P=std::pow(Z,-.7f),A=.2f+.2f*std::min(1.f,Str(X));const int N=10+(int)U(X,0,10);for(int i=0;i<N;i++){const float t=X.R.Uni()*.16f;X.Bubble(t,A*.35f*U(X,.2f,1),U(X,900,4200)*P,.15f);}X.NoiseBurst(0,A*.7f,500*P,4.f,.05f,.1f,U(X,1500,2600)*P);X.Sample(4,0,A*.35f,1.5f*std::pow(Z,-.35f));}
static void Grab(Ctx& X){const float Z=std::max(.3f,X.Size/50.f),P=std::pow(Z,-.7f);X.NoiseBurst(0,.3f,900*P,2.f,.008f,.07f,300*P);X.Bubble(U(X,.02f,.04f),.2f,U(X,260,380)*P,.3f);X.Tone(0,.16f,120*P,.08f,80*P,.004f);}
static void Melt_(Ctx& X){const float Z=std::max(.3f,X.Size/50.f),P=std::pow(Z,-.6f);X.NoiseBurst(0,.22f,700*P,2.2f,.12f,.6f,190*P);for(int i=0;i<22;i++){const float t=X.R.Uni()*.55f;X.Bubble(t,.07f*(1-t)*U(X,.3f,1),U(X,250,1500)*P,.1f);}X.Sample(4,.02f,.45f,std::pow(Z,-.3f));}
static void Reform(Ctx& X){const float Z=std::max(.3f,X.Size/50.f),P=std::pow(Z,-.6f);X.NoiseBurst(0,.2f,220*P,2.5f,.25f,.2f,1100*P);X.Tone(.03f,.12f,90*P,.35f,220*P,.15f);for(int i=0;i<16;i++){const float t=X.R.Uni()*.42f;X.Bubble(t,.06f*U(X,.3f,1),(350+2200*t)*P*U(X,.8f,1.2f),.16f);}}
static void Hurt(Ctx& X){Splat(X);X.Tone(0,.18f,U(X,520,640),.22f,210,.004f);X.NoiseBurst(.01f,.18f,2600,5.f,.005f,.1f,900);}
static void BlobBack(Ctx& X){X.NoiseBurst(0,.24f,260,3.f,.16f,.1f,1700);for(int i=0;i<12;i++)X.Bubble(.05f+X.R.Uni()*.16f,.07f,U(X,500,2400),.2f);X.Tone(.17f,.25f,140,.12f,310,.008f);X.Sample(0,.17f,.3f,1.f);}
static void Clench(Ctx& X){const float Z=std::max(.3f,X.Size/50.f),P=std::pow(Z,-.6f);float t=0;for(int i=0;i<16&&t<.28f;i++){t+=U(X,.008f,.03f)*(1.f-i*.03f);X.Tone(t,.055f*U(X,.5f,1),U(X,190,290)*P*(1+t*2.2f),.022f,0,.001f);X.NoiseBurst(t,.05f,900*P,3.f,.001f,.012f);}X.NoiseBurst(0,.12f,420*P,1.6f,.06f,.14f,800*P);}
static void Grow(Ctx& X,int Stage)
{
	const float P=std::pow(.72f,(float)Stage-1),Len=.55f+.22f*Stage;
	for(int i=0;i<22+Stage*6;i++){const float t=X.R.Uni()*Len;X.Bubble(t,.035f+.05f*t/Len,(330+900*t/Len)*P*U(X,.8f,1.25f),.12f);}
	X.Tone(0,.2f,70*P,Len+.3f,210*P,Len*.6f);X.Tone(0,.09f,139*P,Len+.3f,420*P,Len*.6f);X.NoiseBurst(0,.12f,240*P,2.f,Len*.7f,.3f,1300*P);
	X.Tone(Len,.32f,150*P,.28f+.09f*Stage,62*P,.004f);for(int k=0;k<3;k++)X.Tone(Len+.02f*k,.07f,(523.f*(k==0?1:k==1?1.5f:2.f))*P,.7f,0,.02f);X.Sample(2,Len,.35f,P);
}
static void Grow1(Ctx& X){Grow(X,1);} static void Grow2(Ctx& X){Grow(X,2);} static void Grow3(Ctx& X){Grow(X,3);} static void Grow4(Ctx& X){Grow(X,4);}
// going flat: the body slaps outward, then a long thinning ooze finds the cracks
static void PuddleIn(Ctx& X)
{
	const float Z=std::max(.3f,X.Size/50.f),P=std::pow(Z,-.6f);X.Tone(0,.24f,115*P,.16f,48*P,.012f);X.NoiseBurst(.02f,.26f,1300*P,.8f,.02f,.11f,420*P);X.NoiseBurst(.1f,.13f,620*P,3.6f,.1f,.55f,150*P);
	float t=.16f;for(int i=0;i<16&&t<.9f;i++){t+=U(X,.016f,.05f)*(1+i*.12f);X.Bubble(t,.075f*std::exp(-t*1.6f)*U(X,.4f,1),U(X,900,3400)*P*(1-t*.4f),.06f);}X.Sample(4,.01f,.42f,std::pow(Z,-.3f)*.9f);
}
// gathering up: a suck of air from under it, ripples closing in, one round plop
static void PuddleOut(Ctx& X)
{
	const float Z=std::max(.3f,X.Size/50.f),P=std::pow(Z,-.6f);X.NoiseBurst(0,.17f,340*P,4.f,.3f,.05f,2100*P);float t=0,Gap=.075f;for(int i=0;i<14&&t<.4f;i++){t+=Gap;Gap*=.86f;X.Bubble(t,.04f+.008f*i,(520+120*i)*P*U(X,.9f,1.1f),.24f);}
	X.Tone(.36f,.34f,105*P,.13f,260*P,.006f);X.NoiseBurst(.37f,.2f,900*P,1.4f,.003f,.05f,300*P);X.Bubble(.375f,.2f,330*P,.35f);X.Sample(3,.33f,.3f,std::pow(Z,-.3f));
}
// ---- water
static void Drip(Ctx& X){const float F=U(X,850,2100);const float S=.4f+.6f*std::min(1.f,Str(X));X.Bubble(0,.3f*S,F,.22f);X.NoiseBurst(0,.07f*S,5200,1.5f,.0002f,.006f);if(X.R.Uni()<.5f)X.Bubble(U(X,.04f,.09f),.06f*S,F*U(X,1.6f,2.6f),.2f);}
static void RainDrop(Ctx& X){const float S=Str(X);X.NoiseBurst(0,.12f*S,U(X,3500,7000),1.2f,.0001f,.008f);X.Bubble(.001f,.12f*S,U(X,2200,5200),.15f);if(X.Mat==Glass||X.Mat==Tin)X.Impact(X.Mat,60,S*.12f,1.6f);}
static void FishPlop(Ctx& X){X.NoiseBurst(0,.3f,1400,.8f,.002f,.06f,500);X.Bubble(.02f,.45f,U(X,170,260),.35f);X.Bubble(.09f,.2f,U(X,320,480),.3f);for(int i=0;i<14;i++)X.Bubble(.08f+X.R.Exp()*.12f,.045f*U(X,.3f,1),U(X,900,3600),.15f);}
static void FountainBurst(Ctx& X){const float S=Str(X);X.NoiseBurst(0,.28f*S,900,.7f,.12f,.9f,2400);X.NoiseBurst(.05f,.12f*S,5200,1.f,.2f,1.1f);for(int i=0;i<44;i++){const float t=X.R.Uni()*1.4f;X.Bubble(t,.06f*S*U(X,.3f,1)*std::exp(-t),U(X,280,2400),.14f);}}
static void SaltFizz(Ctx& X){for(int i=0;i<40;i++)X.Bubble(X.R.Uni()*.7f,.03f*U(X,.3f,1),U(X,2500,8000),.1f);X.NoiseBurst(0,.14f,6500,.8f,.02f,.6f,0,2);}
static void BucketFill(Ctx& X){const float S=.4f+.6f*std::min(1.f,Str(X));X.NoiseBurst(0,.2f*S,330,6.f,.2f,1.6f,980);X.NoiseBurst(0,.14f*S,2600,.8f,.1f,1.5f);for(int i=0;i<34;i++){const float t=X.R.Uni()*1.5f;X.Bubble(t,.055f*S*U(X,.3f,1),U(X,350,900)*(1+t*.7f),.18f);}X.Impact(X.Mat==Tin?Tin:Wood,90,.12f,1.f);}
// ---- little machines and found things
static void Chime(Ctx& X,float F)
{
	const float S=.35f+.65f*std::min(1.2f,Str(X));F*=U(X,.997f,1.003f);
	X.Tone(0,.30f*S,F,1.9f);X.Tone(0,.10f*S*U(X,.6f,1.3f),F*1.0045f,1.7f);X.Tone(0,.13f*S*U(X,.6f,1.3f),F*2.71f,.75f);X.Tone(0,.075f*S*U(X,.5f,1.4f),F*5.12f,.32f);X.Tone(0,.035f*S*U(X,.5f,1.5f),F*8.2f,.14f);X.NoiseBurst(0,.10f*S,F*7,1.2f,.0002f,.006f);
}
static void Chime1(Ctx& X){Chime(X,523.25f);} static void Chime2(Ctx& X){Chime(X,587.33f);} static void Chime3(Ctx& X){Chime(X,659.26f);} static void Chime4(Ctx& X){Chime(X,783.99f);} static void Chime5(Ctx& X){Chime(X,880.f);}
static void WebPluck(Ctx& X)
{
	const float F=U(X,190,330)*std::pow(100/std::max(40.f,X.Size),.15f),Pos=U(X,.12f,.4f),S=.4f+.6f*std::min(1.f,Str(X));
	for(int n=1;n<=11;n++){const float H=F*n*std::sqrt(1+.0009f*n*n);X.Tone(0,.30f*S*std::fabs(std::sin(3.14159f*n*Pos))/(n*.8f+.4f),H,.9f/(1+n*.35f),H*.985f,.0006f);}
	for(int i=0;i<5;i++)X.Bubble(U(X,.02f,.2f),.025f*S,U(X,2600,6000),.1f);X.NoiseBurst(0,.05f*S,4200,2,.0002f,.008f);
}
static void WebTear(Ctx& X){float t=0;for(int i=0;i<13;i++){t+=U(X,.006f,.05f)*(1-i*.05f);const float F=U(X,240,900)*(1-t*.8f);X.Tone(t,.12f*U(X,.5f,1),F,.09f,F*.6f,.0004f);X.Tone(t,.05f,F*2.02f,.05f,0,.0004f);X.NoiseBurst(t,.16f*U(X,.4f,1),U(X,2500,6500),1.5f,.0002f,.007f);}}
static void ThreadCreak(Ctx& X){float t=0;const float F=U(X,330,520);float Gap=U(X,.028f,.04f);for(int i=0;i<34&&t<.65f;i++){t+=Gap*U(X,.7f,1.35f);Gap*=U(X,.9f,1.02f);const float A=.09f*U(X,.35f,1)*std::sin(3.14f*std::min(1.f,t/.65f));X.Tone(t,A,F*U(X,.96f,1.04f),.035f);X.Tone(t,A*.6f,F*2.63f*U(X,.97f,1.03f),.018f);X.NoiseBurst(t,A*.6f,2400,2,.0003f,.004f);}}
static void Latch(Ctx& X){X.Impact(Brass,28,Str(X)*.7f,1.6f,0,1.4f);X.Impact(Brass,44,Str(X)*.9f,1.5f,U(X,.055f,.075f),1.1f);X.Impact(Wood,90,Str(X)*.25f,1.f,.062f);}
static void JarCork(Ctx& X){for(int i=0;i<7;i++)X.Tone(i*U(X,.008f,.013f),.04f*U(X,.5f,1),U(X,900,1500)+i*90,.02f);const float T0=.11f;X.Tone(T0,.5f,U(X,330,420),.09f,190,.0008f);X.NoiseBurst(T0,.3f,1600,1,.0002f,.012f);X.Impact(Glass,70,.3f*Str(X),1.1f,T0);}
static void CorkPop(Ctx& X){X.Tone(0,.5f,U(X,420,620),.065f,220,.0006f);X.NoiseBurst(0,.34f,1900,.9f,.0002f,.016f);X.Impact(Cork,30,.25f,1.2f,.001f);}
static void TinOpen(Ctx& X){for(int i=0;i<9;i++){const float t=i*U(X,.011f,.017f);X.Tone(t,.035f*U(X,.5f,1),U(X,1900,2500)+i*60,.025f);}X.Impact(Tin,80,.8f*Str(X),1.3f,.14f);X.Tone(.14f,.3f,U(X,190,240),.07f,120,.001f);X.Impact(Tin,80,.2f*Str(X),1.3f,.21f);}
static void BellTab(Ctx& X){const float S=.4f+.6f*std::min(1.f,Str(X)),F=U(X,2050,2150);X.Tone(0,.22f*S,F,1.2f);X.Tone(0,.07f*S,F*1.006f,1.f);X.Tone(0,.1f*S,F*2.41f,.6f);X.Tone(0,.05f*S,F*3.98f,.3f);X.NoiseBurst(0,.1f*S,7000,1,.0002f,.004f);}
static void Ruler(Ctx& X)
{
	const float F=U(X,62,84),S=.4f+.6f*std::min(1.2f,Str(X));float t=0;
	for(int k=1;k<=6;k++){X.Tone(0,.30f*S/k,F*k*U(X,.99f,1.01f),1.1f/std::sqrt((float)k),F*k*1.5f,.002f);}
	X.Tone(0,.09f*S,F*6.27f,.5f,F*6.27f*1.45f);float Gap=.022f;for(int i=0;i<26&&t<.8f;i++){t+=Gap;Gap*=.965f;X.Hit(t,.10f*S*std::exp(-t*3.5f),.3f);X.NoiseBurst(t,.07f*S*std::exp(-t*3),1700,2,.0002f,.005f);}X.Modal(Wood,160,.9f);
}
static void WatchTick(Ctx& X){const float S=.5f+.5f*std::min(1.f,Str(X));X.NoiseBurst(0,.16f*S,6200,3,.0001f,.003f);X.Tone(0,.07f*S,U(X,4100,4300),.018f);X.Tone(0,.05f*S,U(X,6700,6900),.012f);X.NoiseBurst(.0042f,.09f*S,3600,3,.0001f,.004f);X.Tone(.0042f,.05f*S,U(X,1750,1850),.03f);X.Impact(Brass,26,.05f*S,1.6f,.001f);}
static void UiMove(Ctx& X){X.Tone(0,.14f,U(X,660,680),.06f,0,.003f);X.NoiseBurst(0,.05f,3000,2,.001f,.01f);}
static void UiSelect(Ctx& X){X.Tone(0,.14f,U(X,780,790),.16f,0,.004f);X.Tone(.06f,.13f,U(X,1170,1180),.3f,0,.004f);X.Bubble(.06f,.07f,2350);}
static void Dew(Ctx& X,int N){static const float F[6]={587,659,740,880,988,1175};const float H=F[N]*U(X,.996f,1.004f);X.Bubble(0,.2f,H*1.02f,.28f);X.Tone(.012f,.10f,H*2,.7f,0,.004f);X.Tone(.012f,.055f,H*3.01f,.4f,0,.004f);X.Tone(.012f,.02f,H*4.7f,.22f);X.NoiseBurst(0,.05f,6000,1,.0002f,.005f);}
static void Dew1(Ctx& X){Dew(X,0);} static void Dew2(Ctx& X){Dew(X,1);} static void Dew3(Ctx& X){Dew(X,2);} static void Dew4(Ctx& X){Dew(X,3);} static void Dew5(Ctx& X){Dew(X,4);} static void Dew6(Ctx& X){Dew(X,5);}
static void Chord(Ctx& X,float F0,const float* Rat,int N,float Att,float Sec){for(int i=0;i<N;i++){const float t=i*.07f;X.Tone(t,.085f,F0*Rat[i]*U(X,.997f,1.003f),Sec,0,Att);X.Tone(t,.03f,F0*Rat[i]*2.003f,Sec*.6f,0,Att);}}
static void EssHoney(Ctx& X){const float r[4]={1,1.25f,1.5f,2};Chord(X,220,r,4,.08f,1.6f);for(int i=0;i<10;i++)X.Bubble(X.R.Uni()*.5f,.05f,U(X,300,800),.12f);}
static void EssFrost(Ctx& X){const float r[4]={1,1.189f,1.498f,2.245f};Chord(X,880,r,4,.004f,1.4f);for(int i=0;i<18;i++){const float t=X.R.Uni()*.7f;X.Tone(t,.022f,U(X,3200,8400),.09f);X.NoiseBurst(t,.02f,7000,2,.0002f,.004f);}}
static void EssGlow(Ctx& X){const float r[4]={1,1.335f,1.782f,2.67f};Chord(X,392,r,4,.22f,2.1f);X.NoiseBurst(.1f,.06f,3000,3,.5f,.8f,6000);}
static void Bloom(Ctx& X){const float r[5]={1,1.25f,1.5f,1.875f,2.5f};Chord(X,330,r,5,.4f,2.6f);X.NoiseBurst(0,.07f,1500,1,.5f,1.4f,4200);for(int i=0;i<16;i++)X.NoiseBurst(X.R.Uni()*1.4f,.035f,U(X,2500,5200),1.5f,.002f,.02f);}
static void ValveOpen(Ctx& X){for(int i=0;i<30;i++){const float t=i*.018f*U(X,.8f,1.2f);X.Tone(t,.04f*U(X,.4f,1),U(X,880,960)*(1+t*.25f),.04f);X.Tone(t,.02f,U(X,2400,2600)*(1+t*.25f),.03f);}X.Impact(Brass,130,.7f,1.3f,.58f);X.NoiseBurst(.6f,.25f,500,.7f,.3f,1.1f,1800);for(int i=0;i<24;i++)X.Bubble(.62f+X.R.Uni()*.9f,.045f,U(X,300,1600),.14f);}
// ---- leaves and paper (grains, so never the same crackle)
static void Crackle(Ctx& X,int N,float Len,float Lo,float Hi,float A,float Sec){for(int i=0;i<N;i++){const float t=X.R.Uni()*Len;const float a=A*U(X,.15f,1)*U(X,.3f,1)*(1-.6f*t/Len);X.NoiseBurst(t,a,U(X,Lo,Hi),U(X,.9f,3.f),.0002f,U(X,.3f,1.f)*Sec);X.Hit(t,a*.25f,.4f);}}
static void LeafBrush(Ctx& X){const float S=.3f+.7f*std::min(1.f,Str(X));X.Modal(Leaf,X.Size,.5f);X.NoiseBurst(0,.14f*S,U(X,2400,3800),.7f,.04f,.16f,U(X,3800,5600));X.NoiseBurst(U(X,.04f,.09f),.08f*S,U(X,1500,2600),.8f,.03f,.12f);for(int i=0;i<7;i++){const float t=X.R.Uni()*.2f;X.Hit(t,.05f*S,1.2f);X.NoiseBurst(t,.07f*S*U(X,.4f,1),U(X,5000,10000),3.f,.0002f,.004f);}}
static void LeafCrackle(Ctx& X){const float S=.3f+.7f*std::min(1.f,Str(X));X.Modal(Leaf,X.Size*.7f,.6f);Crackle(X,34,.30f,2200,9000,.24f*S,.010f);}
static void LeafTear(Ctx& X){const float S=.4f+.6f*std::min(1.f,Str(X));for(int i=0;i<30;i++){const float t=i*.0075f*U(X,.6f,1.4f);X.NoiseBurst(t,.17f*S*U(X,.3f,1),U(X,1800,3200)*(1+t*2),1.6f,.001f,.011f);}X.NoiseBurst(0,.08f*S,1100,.8f,.06f,.18f,3600);}
static void LeafShatter(Ctx& X){const float S=.4f+.6f*std::min(1.f,Str(X));X.NoiseBurst(0,.34f*S,3400,.6f,.0003f,.04f);Crackle(X,52,.45f,2600,11000,.22f*S,.008f);}
static void PaperRustle(Ctx& X){const float S=.3f+.7f*std::min(1.f,Str(X));X.Modal(Paper,X.Size,.45f);for(int i=0;i<16;i++){const float t=X.R.Uni()*.42f;X.NoiseBurst(t,.12f*S*U(X,.3f,1),U(X,1400,5200),U(X,.6f,1.4f),U(X,.004f,.02f),U(X,.015f,.05f));X.Hit(t,.05f*S,.9f);}}
static void Petal(Ctx& X){const float S=.4f+.6f*std::min(1.f,Str(X));X.NoiseBurst(0,.05f*S,U(X,1600,3000),1.1f,.025f,.08f);X.Bubble(.002f,.035f*S,U(X,900,1400),.3f);X.NoiseBurst(U(X,.03f,.07f),.025f*S,U(X,3000,5000),1.5f,.01f,.04f);}
static void Spore(Ctx& X){const float S=.3f+.7f*std::min(1.f,Str(X));X.Impact(Fungus,X.Size,S*.7f,.6f);X.NoiseBurst(.012f,.20f*S,U(X,500,800),.9f,.03f,.22f,U(X,1700,2600));X.NoiseBurst(.02f,.07f*S,6500,1,.05f,.35f);for(int i=0;i<16;i++)X.NoiseBurst(.05f+X.R.Uni()*.35f,.018f*S,U(X,4500,9500),3,.0002f,.003f);}
static void Boing(Ctx& X){const float S=.4f+.6f*std::min(1.f,Str(X)),F=U(X,96,128);float t=0,h=F;for(int i=0;i<1;i++){X.Tone(t,.42f*S,h,.5f,h*2.3f,.01f);X.Tone(t,.16f*S,h*1.52f,.34f,h*3.2f,.01f);X.Tone(t,.09f*S,h*2.7f,.22f,h*5.1f,.008f);}for(int i=1;i<9;i++)X.Tone(i*.043f,.07f*S/i,h*(1.6f+.12f*i)*U(X,.97f,1.03f),.05f,0,.012f);X.NoiseBurst(0,.12f*S,700,2,.004f,.05f,1600);X.Impact(Fungus,150,S*.5f,.5f);}
// ---- animals
static void Click(Ctx& X,float At,float A,float F){X.Tone(At,A,F*U(X,.9f,1.12f),.012f,0,.0002f);X.Tone(At,A*.5f,F*2.3f*U(X,.9f,1.1f),.007f,0,.0002f);X.NoiseBurst(At,A*.9f,F*2.6f,1.4f,.0001f,.004f);}
static void LouseCurl(Ctx& X){float t=0;for(int i=0;i<8;i++){t+=U(X,.012f,.03f);Click(X,t,.09f*(1+i*.08f)*std::min(1.f,Str(X)+.2f),U(X,1500,2600));}X.Impact(Chitin,45,Str(X)*.5f,1.f,t+.02f);}
static void BeetleCharge(Ctx& X){for(int i=0;i<46;i++){const float t=i*.0135f;const float a=.035f+.09f*i/46.f;X.Tone(t,a*.6f,U(X,135,160),.016f);X.NoiseBurst(t,a,U(X,900,1500),2.2f,.001f,.009f);}for(int i=0;i<3;i++){X.Impact(Chitin,190,.45f*Str(X),.9f,.08f+i*.17f,.45f);X.Tone(.08f+i*.17f,.16f,68,.12f,42,.004f);}X.NoiseBurst(.1f,.14f,3600,1.5f,.2f,.35f);}
static void BeetleCrash(Ctx& X){const float S=Str(X);X.Impact(Chitin,240,S,1.2f,0,.35f);X.Impact(Stone,150,S*.8f,1.f,.004f);X.Tone(0,.55f*S,92,.22f,38,.002f);X.NoiseBurst(0,.3f*S,800,.6f,.001f,.12f,250);for(int i=0;i<12;i++)Click(X,.04f+X.R.Exp()*.09f,.05f*S,U(X,900,2600));}
static void Hatch(Ctx& X){float t=0;for(int i=0;i<14;i++){t+=U(X,.015f,.07f);Click(X,t,.07f*U(X,.4f,1),U(X,2000,4200));}for(int i=0;i<3;i++){const float T0=t+.1f+i*U(X,.11f,.17f);const float F=U(X,2600,3200);X.Tone(T0,.12f,F,.075f,F*1.45f,.012f);X.Tone(T0,.04f,F*2.01f,.055f,F*2.9f,.012f);}}
static void Bite(Ctx& X){const float S=.5f+.5f*std::min(1.f,Str(X));X.Impact(Chitin,70,S,1.6f);X.Impact(Chitin,55,S*.7f,1.6f,U(X,.022f,.035f));Crackle(X,16,.09f,900,4200,.2f*S,.012f);X.Tone(0,.2f*S,160,.06f,80,.002f);}
// flight muscles shivering up to speed: a rising drone that strengthens, with the thorax ticking under it
static void BeeWarmup(Ctx& X){const float F=U(X,212,232);for(int k=1;k<=7;k++){const float A=.11f/std::pow((float)k,.8f);X.Tone(0,A*.45f,F*.32f*k,1.1f,F*.62f*k,.06f);X.Tone(.45f,A,F*.6f*k,1.3f,F*k,.55f);}float t=0,Gap=.09f;for(int i=0;i<22;i++){t+=Gap;Gap*=.9f;Gap=std::max(.022f,Gap);X.NoiseBurst(t,.035f+.002f*i,U(X,380,620)*(1+t),1.5f,.006f,.02f);}}
static void BeeAngry(Ctx& X){const float F=U(X,285,320);float t=0;for(int i=0;i<7;i++){const float H=F*(1+.2f*std::sin(i*1.9f))*U(X,.93f,1.07f);for(int k=1;k<=9;k++)X.Tone(t,.075f/std::pow((float)k,.65f),H*k*U(X,.992f,1.008f),.16f,H*k*U(X,.92f,1.12f),.012f);X.NoiseBurst(t,.07f,U(X,2200,3600),1.2f,.01f,.08f);t+=U(X,.085f,.12f);}}
static void BeeDrink(Ctx& X){float t=0;for(int i=0;i<9;i++){t+=U(X,.09f,.14f);X.Bubble(t,.11f*U(X,.6f,1),U(X,620,980),.4f);X.NoiseBurst(t,.05f,1500,3,.02f,.025f,600);}}
static void AntDrum(Ctx& X){const float B=U(X,.082f,.095f);const float Pat[9]={0,1,2,3,3.5f,4,6,6.5f,7};for(int i=0;i<9;i++){const float t=Pat[i]*B+U(X,0,.006f);const float A=(i%4==0?.13f:.08f)*std::min(1.f,Str(X)+.3f);X.Impact(Cork,34,A*1.6f,1.3f,t,1.3f);Click(X,t,A*.6f,U(X,2400,3000));}}
static void SpiderStep(Ctx& X){const float S=.4f+.6f*std::min(1.f,Str(X));float t=0;for(int i=0;i<3;i++){Click(X,t,.05f*S,U(X,1400,2300));t+=U(X,.018f,.042f);}}
static void SpiderPounce(Ctx& X){X.NoiseBurst(0,.2f,500,1.4f,.1f,.08f,2800);X.Impact(Chitin,130,.7f*Str(X),.7f,.16f,.6f);X.Tone(.16f,.3f,150,.1f,62,.002f);X.NoiseBurst(.17f,.2f,4800,1,.02f,.25f,3000);for(int i=0;i<8;i++)Click(X,.19f+i*.012f,.04f,U(X,1300,2400));}
static void SpiderThrum(Ctx& X){const float F=U(X,56,72);for(int i=0;i<12;i++){const float t=i*.062f;const float a=.2f*std::sin(3.14f*(i+1)/13.f);X.Tone(t,a,F,.09f,0,.012f);X.Tone(t,a*.5f,F*2.02f,.07f,0,.012f);X.Tone(t,a*.25f,F*5.1f,.05f,0,.008f);}}
static void CentiHiss(Ctx& X){const float S=.5f+.5f*std::min(1.f,Str(X));X.NoiseBurst(0,.24f*S,4200,1.4f,.09f,.75f,6200);X.NoiseBurst(.02f,.12f*S,7800,1,.05f,.6f,0,2);for(int i=0;i<22;i++)X.NoiseBurst(.04f+i*.029f,.07f*S*U(X,.3f,1),U(X,3000,5600),2,.003f,.016f);}
static void WoodlouseFlip(Ctx& X){LouseCurl(X);X.Impact(Chitin,70,.4f,.8f,.12f);}
// ---- arrivals, big water, things from outside
static void WaterRush(Ctx& X)
{
	const float S=.4f+.6f*std::min(1.2f,Str(X));
	X.NoiseBurst(0,.20f*S,240,.8f,1.3f,.7f,900,1);X.NoiseBurst(.1f,.34f*S,520,.6f,1.5f,.8f,2600);X.NoiseBurst(.6f,.15f*S,3800,.7f,1.0f,.9f,6200);X.NoiseBurst(1.6f,.12f*S,1800,.7f,.2f,1.0f,600);
	for(int i=0;i<88;i++){const float t=std::sqrt(X.R.Uni())*2.0f;X.Bubble(t,.07f*S*U(X,.3f,1)*(.2f+t*.4f),U(X,220,700)*(1+t*U(X,.4f,1.4f)),.2f);}
}
static void Cannonball(Ctx& X)
{
	const float S=.5f+.5f*std::min(1.3f,Str(X));X.V.NoiseCap=MaxNoiseWide;
	X.Tone(0,.75f*S,95,.45f,38,.004f);X.Bubble(.015f,.55f*S,U(X,92,112),.55f);X.Bubble(.13f,.34f*S,U(X,150,180),.6f);X.Bubble(.27f,.18f*S,U(X,240,300),.5f);   // the deep plop and the hole closing
	X.NoiseBurst(0,.85f*S,1300,.6f,.002f,.11f,500);X.NoiseBurst(0,.40f*S,4800,.8f,.001f,.05f);X.NoiseBurst(.04f,.42f*S,700,.5f,.05f,.7f,1900);X.NoiseBurst(.12f,.20f*S,3200,.6f,.18f,.9f,5200);X.NoiseBurst(0,.45f*S,160,.8f,.01f,.35f,70,0);
	X.Sample(2,0,.6f*S,.6f);X.Sample(1,.09f,.4f*S,.75f);
	for(int i=0;i<22;i++){const float t=.04f+X.R.Exp()*.11f;X.Bubble(t,.12f*S*U(X,.3f,1),U(X,260,1400),.2f);}
	for(int i=0;i<60;i++){const float t=.45f+X.R.Exp()*.45f;if(t>2.6f)continue;X.Bubble(t,.075f*S*U(X,.2f,1)*std::exp(-(t-.45f)*.9f),U(X,900,4400),.18f);}   // the rain coming back down
	for(int i=0;i<10;i++){const float t=U(X,.55f,1.7f);X.NoiseBurst(t,.09f*S*U(X,.3f,1),U(X,2500,7000),1.3f,.0002f,.012f);}
}
// a child's shoes on a stone path: quick steps coming nearer, two braking ones, a scuff
static void RunSteps(Ctx& X)
{
	const float S=.5f+.5f*std::min(1.2f,Str(X));X.V.NoiseCap=MaxNoiseWide;X.Modal(Stone,70,.45f,2.f);
	const float At[9]={0,.23f,.45f,.66f,.87f,1.08f,1.30f,1.56f,1.86f};
	for(int i=0;i<9;i++){const float t=At[i]+U(X,-.012f,.012f),A=S*(.22f+.78f*std::pow((i+1)/9.f,1.6f))*(i&1?.85f:1.f);
		X.Tone(t,.24f*A,U(X,125,165),.05f,75,.002f);X.Hit(t,.16f*A,.7f);X.NoiseBurst(t,.30f*A,U(X,1300,2100),.9f,.0006f,.014f);X.NoiseBurst(t+U(X,.028f,.045f),.11f*A,U(X,2800,4600),1.1f,.004f,.022f);}
	X.NoiseBurst(1.90f,.17f*S,3400,1.f,.03f,.11f,1500);X.Hit(2.04f,.05f*S,.9f);X.Tone(2.04f,.07f*S,110,.05f,70,.003f);
}
static void BagDrop(Ctx& X)
{
	const float S=.5f+.5f*std::min(1.2f,Str(X));X.V.NoiseCap=8;X.Impact(Wood,160,.35f*S,.3f);
	X.Tone(0,.5f*S,U(X,80,95),.13f,48,.004f);X.NoiseBurst(0,.45f*S,480,.8f,.003f,.05f,220);X.NoiseBurst(.008f,.20f*S,1800,.8f,.004f,.04f);
	X.Tone(.11f,.2f*S,U(X,70,85),.09f,45,.005f);X.NoiseBurst(.11f,.2f*S,900,.9f,.02f,.09f);X.NoiseBurst(.22f,.07f*S,2600,.8f,.05f,.15f,1400);
	for(int i=0;i<3;i++){const float t=.02f+i*U(X,.035f,.07f),F=U(X,3100,4200);X.Tone(t,.035f*S,F,.09f);X.Tone(t,.018f*S,F*1.53f,.05f);}   // the buckle
}
static void BikeBell(Ctx& X)
{
	const float S=.4f+.6f*std::min(1.f,Str(X)),F=U(X,2180,2260);
	for(int k=0;k<2;k++){const float t=k*.17f,A=S*(k?1.f:.85f),D=k?1.1f:.5f;
		X.Tone(t,.16f*A,F,D);X.Tone(t,.11f*A,F*1.0065f,D);X.Tone(t,.08f*A,F*2.32f,D*.6f);X.Tone(t,.05f*A,F*2.345f,D*.5f);X.Tone(t,.045f*A,F*3.9f,D*.28f);X.NoiseBurst(t,.16f*A,6500,1.2f,.0002f,.006f);X.Tone(t,.05f*A,620,.025f);}
}
static void Page(Ctx& X)
{
	const float S=.4f+.6f*std::min(1.f,Str(X));X.Modal(Paper,70,.25f);
	X.NoiseBurst(0,.085f*S,U(X,1700,2300),.9f,.05f,.07f,U(X,4200,5200));X.NoiseBurst(U(X,.10f,.12f),.13f*S,U(X,3000,4200),.8f,.002f,.022f,1800);X.Hit(.11f,.05f*S,.5f);X.NoiseBurst(.14f,.045f*S,1300,.8f,.01f,.07f);
}
static void PopUp(Ctx& X)
{
	const float S=.4f+.6f*std::min(1.f,Str(X)),F=U(X,420,520);
	X.Bubble(0,.20f*S,F,.9f);X.Bubble(U(X,.035f,.05f),.07f*S,F*U(X,1.9f,2.3f),.6f);X.NoiseBurst(0,.08f*S,1800,1.4f,.001f,.012f,700);X.Tone(0,.06f*S,F*.45f,.035f,F*.3f,.003f);
}
// ---- the little folk, and small things that fly or bend
static void FolkStep(Ctx& X){const float S=.3f+.7f*std::min(1.f,Str(X));X.Impact(Wood,14,S*.22f,.6f);X.NoiseBurst(0,.07f*S,U(X,900,2200),1.f,.002f,.016f);X.Tone(0,.04f*S,U(X,180,260),.025f,110,.002f);}
static void FolkHello(Ctx& X)
{
	const float S=.4f+.6f*std::min(1.f,Str(X)),F=U(X,480,900);float t=0;const int N=2+(int)U(X,0,2.99f);
	for(int i=0;i<N;i++){const float H=F*U(X,.8f,1.35f),L=U(X,.06f,.12f),E=H*U(X,.75f,1.5f);X.Tone(t,.09f*S,H,L*1.6f,E,.018f);X.Tone(t,.045f*S,H*2.02f,L,E*2.02f,.018f);X.Tone(t,.02f*S,H*3.05f,L*.7f,E*3.05f,.02f);X.NoiseBurst(t,.025f*S,H*3.6f,4.f,.015f,L*.5f);t+=L+U(X,.01f,.05f);}
}
static void Puff(Ctx& X)
{
	const float S=.4f+.6f*std::min(1.f,Str(X));X.NoiseBurst(0,.17f*S,900,.8f,.025f,.14f,2400);X.NoiseBurst(.03f,.07f*S,5200,.7f,.09f,.4f,7600);X.Impact(Leaf,30,.12f*S,.4f);
	for(int i=0;i<18;i++){const float t=.02f+X.R.Exp()*.13f;X.Hit(t,.012f*S,.25f);X.Tone(t,.010f*S*U(X,.3f,1),U(X,4500,8500),.008f);}
}
static void WingWhirr(Ctx& X)
{
	const float S=.4f+.6f*std::min(1.f,Str(X));X.V.NoiseCap=MaxNoiseWide;Click(X,0,.11f*S,1900);Click(X,.05f,.08f*S,2400);
	const float F=U(X,95,125);for(int i=0;i<34;i++){const float t=.18f+i*U(X,.022f,.026f),A=S*std::min(1.f,i/6.f+.2f)*(1-i/38.f);X.Tone(t,.07f*A,F*U(X,.94f,1.06f),.024f,0,.004f);X.Tone(t,.04f*A,F*3.1f,.016f,0,.003f);if(i%2==0)X.NoiseBurst(t,.07f*A,U(X,1100,2200),1.2f,.004f,.016f);}
}
static void Stretch(Ctx& X)
{
	const float S=.4f+.6f*std::min(1.f,Str(X)),P=std::pow(std::max(.3f,X.Size/50.f),-.5f);float t=0,Gap=.034f;const float F=U(X,150,200)*P;
	for(int i=0;i<10;i++){t+=Gap*U(X,.8f,1.2f);Gap*=.93f;X.Tone(t,.055f*S*U(X,.5f,1),F*(1+i*.07f),.022f,0,.002f);X.Tone(t,.022f*S,F*(1+i*.07f)*2.7f,.012f,0,.001f);}
	X.NoiseBurst(0,.09f*S,500*P,3.f,.12f,.12f,1100*P);X.Bubble(t,.04f*S,700*P,.3f);
}
static void FungusBend(Ctx& X)
{
	const float S=.4f+.6f*std::min(1.f,Str(X));X.Tone(0,.14f*S,U(X,120,150),.16f,70,.02f);X.NoiseBurst(0,.11f*S,520,2.4f,.04f,.12f,240);float t=.02f;for(int i=0;i<8;i++){t+=U(X,.014f,.035f);X.Tone(t,.035f*S,U(X,330,430)*(1-t),.02f,0,.002f);}
}
// ---- the world outside and the old house itself
static void BirdCall(Ctx& X)
{
	const float S=.4f+.6f*std::min(1.f,Str(X)),F=U(X,2300,3900);const int Kind=(int)U(X,0,2.99f),N=Kind==0?2:Kind==1?3+(int)U(X,0,3):7;float t=0;
	for(int i=0;i<N;i++){const float H=F*(Kind==0?(i?.79f:1.f):U(X,.85f,1.2f)),L=Kind==0?.24f:Kind==1?U(X,.07f,.13f):.035f,E=H*(Kind==0?.96f:U(X,.7f,1.45f));X.Tone(t,.11f*S,H,L*1.3f,E,L*.25f);X.Tone(t,.018f*S,H*2.01f,L,E*2.01f,L*.25f);t+=L+(Kind==2?.018f:U(X,.05f,.13f));}
}
static void IronCreak(Ctx& X)
{
	const float S=.4f+.6f*std::min(1.f,Str(X));X.Modal(Brass,420,.55f,1.6f);float t=0,Gap=U(X,.035f,.06f);const float F=U(X,170,330),Len=U(X,.5f,1.2f);
	for(int i=0;i<40&&t<Len;i++){t+=Gap*U(X,.6f,1.4f);Gap*=U(X,.9f,1.06f);const float A=S*U(X,.3f,1)*std::sin(3.14f*std::min(1.f,t/Len));X.Tone(t,.06f*A,F*U(X,.97f,1.03f),.06f);X.Tone(t,.035f*A,F*2.76f,.045f);X.Tone(t,.018f*A,F*5.4f,.025f);X.Hit(t,.035f*A,.35f);}
	if(X.R.Uni()<.5f){X.Hit(t+U(X,.1f,.4f),.14f*S,.2f);}   // the tick of it settling
}
static void GlassGust(Ctx& X)
{
	const float S=.4f+.6f*std::min(1.f,Str(X)),D=U(X,1.1f,2.0f);X.Modal(Glass,500,.35f,1.f);
	X.NoiseBurst(0,.17f*S,U(X,260,380),1.1f,D,D*1.6f,U(X,600,850));X.NoiseBurst(.2f,.06f*S,U(X,1100,1600),2.5f,D,D*1.3f,U(X,1700,2300));
	for(int i=0;i<14;i++){const float t=D*U(X,.6f,1.5f);X.Hit(t,.022f*S*U(X,.3f,1),.15f);}
}
// ---- loops: the recipe sets the body up, GenTick keeps it going
static void RollLoop(Ctx& X){const int M=X.C.Fam==FamilyId("marble_roll_loop")?Glass:X.C.Fam==FamilyId("pot_roll_loop")?(X.Mat==Tin||X.Mat==Glass||X.Mat==Ceramic?X.Mat:Clay):Wood;X.Modal(M,M==Glass&&X.Size<30?X.Size*1.5f:X.Size,1.f,2.2f);X.V.Size=X.Size;}
static void WaterLoop(Ctx&){}
static void BuzzLoop(Ctx& X){X.V.F=U(X,205,232);}
static void CentiLoop(Ctx& X){X.Modal(Chitin,60,1.f,2.f);}
static void AntLoop(Ctx& X){X.Modal(Chitin,14,1.f,3.f);}
static void RainLoop(Ctx& X){X.Modal(Glass,320,1.f,2.5f);}
static void Nothing(Ctx&){}
}
using namespace Rcp;
const Family Families[]={
//  name               recipe       pri  gen          ambient trim
	{"thud_clay",Thud<Clay>,2,0,false,1},{"thud_wood",Thud<Wood>,2,0,false,1},{"thud_glass",Thud<Glass>,2,0,false,1},{"thud_metal",ThudMetal,2,0,false,1},{"thud_brass",Thud<Brass>,2,0,false,1},{"thud_tin",Thud<Tin>,2,0,false,1},
	{"thud_paper",ThudPaper,1.6f,0,false,1},{"thud_ceramic",Thud<Ceramic>,2,0,false,1},{"thud_stone",Thud<Stone>,2,0,false,1},{"thud_soil",Thud<Soil>,1.5f,0,false,1},{"thud_moss",Thud<Moss>,1.4f,0,false,1},{"thud_leaf",ThudLeaf,1.4f,0,false,1},{"thud_chitin",Thud<Chitin>,1.6f,0,false,1},{"thud_cork",Thud<Cork>,1.6f,0,false,1},{"thud_fungus",Thud<Fungus>,1.4f,0,false,1},{"thud_gel",Thud<Gel>,1.4f,0,false,1},{"thud_ice",Thud<Ice>,2,0,false,1},
	{"break_clay",BreakClay,3.5f,0,false,1},{"break_glass",BreakGlass,3.5f,0,false,1},{"break_ceramic",BreakCeramic,3.5f,0,false,1},{"break_wood",BreakGeneric,3,0,false,1},
	{"marble_click",MarbleClick,1.6f,0,false,1},{"domino",Domino,1.8f,0,false,1},
	{"splat",Splat,3,0,false,1},{"jump",Jump,3,0,false,1},{"launch",Launch,3,0,false,1},{"peel",Peel,2,0,false,1},{"grab",Grab,2,0,false,1},{"melt",Melt_,2.5f,0,false,1},{"reform",Reform,2.5f,0,false,1},{"hurt",Hurt,3.5f,0,false,1},{"blob_back",BlobBack,2.5f,0,false,1},{"clench",Clench,2,0,false,1},{"puddle_in",PuddleIn,2.5f,0,false,1},{"puddle_out",PuddleOut,2.5f,0,false,1},
	{"grow_stage_1",Grow1,4,0,false,1},{"grow_stage_2",Grow2,4,0,false,1},{"grow_stage_3",Grow3,4,0,false,1},{"grow_stage_4",Grow4,4,0,false,1},
	{"drip",Drip,1,0,true,1},{"rain_drop",RainDrop,.8f,0,true,1},{"fish_plop",FishPlop,2,0,false,1},{"fountain_burst",FountainBurst,3,0,false,1},{"salt_fizz",SaltFizz,2,0,false,1},{"bucket_fill",BucketFill,2,0,false,1},
	{"chime_1",Chime1,2.5f,0,false,1},{"chime_2",Chime2,2.5f,0,false,1},{"chime_3",Chime3,2.5f,0,false,1},{"chime_4",Chime4,2.5f,0,false,1},{"chime_5",Chime5,2.5f,0,false,1},
	{"web_pluck",WebPluck,2,0,false,1},{"web_tear",WebTear,2.5f,0,false,1},{"thread_creak",ThreadCreak,1.5f,0,false,1},{"latch",Latch,2,0,false,1},{"jar_cork",JarCork,2.5f,0,false,1},{"cork_pop",CorkPop,2.5f,0,false,1},{"tin_open",TinOpen,2.5f,0,false,1},{"bell_tab",BellTab,2.5f,0,false,1},{"ruler_twang",Ruler,2.5f,0,false,1},{"watch_tick",WatchTick,.7f,0,true,1},
	{"ui_move",UiMove,3,0,false,1},{"ui_select",UiSelect,3,0,false,1},{"dew_1",Dew1,2.5f,0,false,1},{"dew_2",Dew2,2.5f,0,false,1},{"dew_3",Dew3,2.5f,0,false,1},{"dew_4",Dew4,2.5f,0,false,1},{"dew_5",Dew5,2.5f,0,false,1},{"dew_6",Dew6,2.5f,0,false,1},
	{"essence_honey",EssHoney,3,0,false,1},{"essence_frost",EssFrost,3,0,false,1},{"essence_glow",EssGlow,3,0,false,1},{"bloom",Bloom,3,0,false,1},{"valve_open",ValveOpen,3,0,false,1},
	{"leaf_brush",LeafBrush,1,0,false,1},{"leaf_crackle",LeafCrackle,1.5f,0,false,1},{"leaf_tear",LeafTear,2,0,false,1},{"leaf_shatter",LeafShatter,2.5f,0,false,1},{"paper_rustle",PaperRustle,1.4f,0,false,1},{"petal",Petal,.8f,0,false,1},{"spore",Spore,1.8f,0,false,1},{"boing",Boing,2.5f,0,false,1},
	{"woodlouse_curl",LouseCurl,1.5f,0,false,1},{"woodlouse_flip",WoodlouseFlip,1.5f,0,false,1},{"beetle_charge",BeetleCharge,3,0,false,1},{"beetle_crash",BeetleCrash,3.5f,0,false,1},{"hatch",Hatch,2,0,false,1},{"bite",Bite,3,0,false,1},
	{"bee_warmup",BeeWarmup,2,0,false,1},{"bee_angry",BeeAngry,2.5f,0,false,1},{"bee_drink",BeeDrink,1.5f,0,false,1},{"ant_drum",AntDrum,1.8f,0,false,1},{"spider_step",SpiderStep,1.2f,0,false,1},{"spider_pounce",SpiderPounce,3,0,false,1},{"spider_thrum",SpiderThrum,2,0,false,1},{"centipede_hiss",CentiHiss,3,0,false,1},
	{"water_rush",WaterRush,3,0,false,1},{"cannonball",Cannonball,4,0,false,1},{"run_steps",RunSteps,3,0,false,1},{"bag_drop",BagDrop,3,0,false,1},{"bike_bell",BikeBell,3,0,false,1},{"page",Page,2.5f,0,false,1},{"pop_up",PopUp,2.5f,0,false,1},
	{"folk_step",FolkStep,.5f,0,true,1},{"folk_hello",FolkHello,1.6f,0,false,1},{"puff",Puff,1.8f,0,false,1},{"wing_whirr",WingWhirr,1.6f,0,false,1},{"stretch",Stretch,1.5f,0,false,1},{"fungus_bend",FungusBend,1.4f,0,false,1},
	{"bird_call",BirdCall,.8f,0,true,1},{"iron_creak",IronCreak,.8f,0,true,1},{"glass_gust",GlassGust,.7f,0,true,1},
	// loops
	{"wind_high",Nothing,1.6f,GenRoof,true,1},{"fountain_loop",Nothing,1.6f,GenFount,true,1},
	{"marble_roll_loop",RollLoop,1.5f,GenPropRoll,false,2.4f},{"wood_roll_loop",RollLoop,1.5f,GenPropRoll,false,1},{"pot_roll_loop",RollLoop,1.6f,GenPropRoll,false,1},
	{"water_run_loop",WaterLoop,1.6f,GenWater,true,1},{"rain_glass_loop",RainLoop,1,GenRain,true,1},{"steam_hiss_loop",Nothing,1,GenHiss,true,1},
	{"firefly_hum",Nothing,.6f,GenHum,true,1},{"butterfly_flutter",Nothing,.8f,GenFlutter,true,1},{"snail_slide",Nothing,.9f,GenSlide,true,2.6f},{"pulley_loop",Nothing,1.4f,GenPulley,false,1},
	{"bee_buzz_loop",BuzzLoop,2,GenBuzz,false,1},{"ant_steps_loop",AntLoop,.8f,GenSteps,true,1},{"centipede_run_loop",CentiLoop,2,GenSteps,false,1},
};
const int FamilyCount=(int)(sizeof(Families)/sizeof(Families[0]));

void GenTick(Voice& V,int Frames)
{
	const float Dt=(float)Frames/Rate,L=V.Level,Rt=std::max(.05f,V.GenRate);
	Cmd C;C.Key=V.Key;Ctx X{V,V.R,C,L,V.Size,V.Wet,V.Damp,1,Rt,1,V.Mat,{{nullptr}},{{0}},{0}};
	auto Held=[&](int i,float Amp,float Hz,float Q,int Mode){NoiseL& N=V.Noise[i];if(!N.Live){N=NoiseL();N.Live=true;N.Dec=1;N.Env=1;N.At=V.Age;N.Att=1;N.F=Hz;}N.Amp+=(Amp-N.Amp)*.1f;N.F+=(Hz-N.F)*.1f;N.Q=Q;N.Mode=Mode;};
	auto Poisson=[&](float Hz){return V.R.Uni()<Hz*Dt;};
	switch(V.Gen)
	{
	case GenPropRoll:
	{
		V.Acc+=(50+260*Rt)*Dt;while(V.Acc>=1){V.Acc-=1;X.Hit(0,.010f*L*(.2f+V.R.Exp()),Mats[V.Mat].ContactMs*1.4f);}
		V.Acc2+=(3+9*Rt)*Dt*std::sqrt(60/std::max(10.f,V.Size));if(V.Acc2>=1){V.Acc2-=V.R.Range(.8f,1.3f);X.Hit(V.R.Uni()*Dt,.06f*L*V.R.Range(.4f,1),Mats[V.Mat].ContactMs*1.8f);if(V.Acc2<0)V.Acc2=0;} // the flat spot coming round
		Held(0,.025f*L*(.4f+.6f*Rt),std::min(3200.f,900/std::pow(std::max(.2f,V.Size/60),.4f))*(.7f+Rt*.5f),1.2f,1);if(V.Mat==Glass)Held(1,.012f*L*(.3f+Rt),5200,2.5f,1);
		break;
	}
	case GenWater:
		if(Poisson(34*Rt*(L*.7f+.3f)))X.Bubble(0,.07f*L*V.R.Range(.2f,1),V.R.Range(350,1900),.16f);
		if(Poisson(5*Rt))X.Bubble(0,.09f*L,V.R.Range(180,420),.3f);
		Held(0,.075f*L,900+500*Rt+V.R.Range(-150,150),.8f,1);Held(1,.022f*L,4800,1.f,1);break;
	case GenBuzz:
	{
		V.Acc+=Dt*V.R.Range(.5f,1.5f);const float F=V.F*Rt*(1+.018f*std::sin(V.Acc*37)+.012f*std::sin(V.Acc*13.3f));
		for(int k=0;k<12;k++){ToneL& T=V.Tone[k];if(!T.Live){T=ToneL();T.Live=true;T.Dec=1;T.Env=1;T.At=V.Age;T.Att=1;T.F=F*(k+1);}T.F=F*(k+1)*(k&1?1.004f:1.f);const float A=.085f*L/std::pow(k+1.f,.85f)*(k==3||k==4?1.7f:1.f);T.Amp+=(A-T.Amp)*.08f;}
		Held(0,.014f*L,2500*Rt,1.3f,1);break;
	}
	case GenSteps:
	{
		const bool Centi=V.NM&&V.Size>30;V.Acc2+=Dt;const float Wave=Centi?.55f+.45f*std::sin(V.Acc2*Tau*6.5f*Rt):1.f;
		V.Acc+=(Centi?46.f:70.f)*Rt*Dt;if(V.Acc>=1){V.Acc-=V.R.Range(.7f,1.35f);if(V.Acc<0)V.Acc=0;const float A=(Centi?.11f:.028f)*L*Wave*V.R.Range(.3f,1);X.Hit(0,A,Mats[Chitin].ContactMs*V.R.Range(.8f,2.f));if(Centi||V.R.Uni()<.35f)X.NoiseBurst(0,A*.6f,V.R.Range(3000,7000),1.6f,.0002f,.004f);}
		if(Centi)Held(1,.018f*L*Wave,2600,1.1f,1);break;
	}
	case GenRain:
		if(Poisson(70*Rt)){const float A=.05f*L*V.R.Uni()*V.R.Uni();X.Hit(0,A,.12f);X.NoiseBurst(0,A*1.4f,V.R.Range(2500,8000),1.3f,.0001f,.006f);}
		if(Poisson(6*Rt))X.Bubble(0,.02f*L,V.R.Range(2000,4800));Held(3,.022f*L*Rt,3200,.6f,1);break;
	case GenHiss:
		if(Poisson(14)){V.Acc=V.R.Range(.4f,1.4f);}V.Acc+=(1-V.Acc)*Dt*9;Held(0,.085f*L*V.Acc,5200*std::sqrt(Rt),1.1f,1);Held(1,.03f*L*V.Acc,1500,.9f,1);if(Poisson(9*L))X.NoiseBurst(0,.05f*L,V.R.Range(700,2200),2,.001f,.012f);break;
	case GenHum:
	{
		V.Acc+=Dt;const float Am=.6f+.4f*std::sin(V.Acc*2.1f)*std::sin(V.Acc*.77f+1);
		const float F[4]={176,353,4120,4153},A[4]={.028f,.012f,.008f,.008f};for(int k=0;k<4;k++){ToneL& T=V.Tone[k];if(!T.Live){T=ToneL();T.Live=true;T.Dec=1;T.Env=1;T.At=V.Age;T.Att=1;}T.F=F[k]*Rt;T.Amp+=(A[k]*L*Am-T.Amp)*.05f;}break;
	}
	case GenFlutter:
		V.Acc+=10.5f*Rt*Dt;if(V.Acc>=1){V.Acc-=V.R.Range(.85f,1.15f);const float A=.09f*L*V.R.Range(.5f,1);X.NoiseBurst(0,A,V.R.Range(500,900),.9f,.008f,.028f);X.NoiseBurst(.031f,A*.6f,V.R.Range(1100,1900),.9f,.006f,.022f);X.NoiseBurst(.004f,A*.2f,V.R.Range(3800,5600),1.2f,.004f,.012f);}break;
	case GenSlide:
		V.Acc+=Dt*(.9f+Rt*.6f);Held(0,.04f*L*(.6f+.4f*std::sin(V.Acc*Tau)),620+180*std::sin(V.Acc*2.6f),3.2f,1);if(Poisson(16*Rt))X.Bubble(0,.022f*L*V.R.Uni(),V.R.Range(1100,3400),.15f);break;
	case GenPulley:
		V.Acc+=1.7f*Rt*Dt;if(V.Acc>=1){V.Acc-=1;const float F=V.R.Range(1250,1500);X.Tone(0,.05f*L,F,.2f,F*1.22f,.05f);X.Tone(0,.022f*L,F*2.76f,.14f,F*3.3f,.05f);}
		V.Acc2+=13*Rt*Dt;if(V.Acc2>=1){V.Acc2-=V.R.Range(.8f,1.25f);if(V.Acc2<0)V.Acc2=0;X.Tone(0,.04f*L,V.R.Range(420,560),.02f);X.NoiseBurst(0,.04f*L,2100,2,.0002f,.004f);}break;
	case GenRoof:
		{
			V.Acc+=Dt*V.R.Range(.7f,1.3f);const float G=std::max(.15f,.6f+.28f*std::sin(V.Acc*.9f)+.2f*std::sin(V.Acc*2.3f+1.7f));
			Held(0,.13f*L*G,(330+260*G)*Rt,1.1f,1);Held(1,.015f*L*G*G*G,(1250+500*G)*Rt,7.f,1);Held(2,.13f*L*(.5f+.5f*G),170,.7f,0);Held(3,.004f*L*G,3200,.8f,1);
			break;
		}
	case GenFount:
		{
			V.Acc+=Dt;const float J=1+.12f*std::sin(V.Acc*7.3f)+.09f*std::sin(V.Acc*3.1f+2);
			if(Poisson(62*Rt))X.Bubble(0,.050f*L*V.R.Range(.2f,1),V.R.Range(500,2300),.18f);
			if(Poisson(9*Rt))X.Bubble(0,.085f*L*V.R.Range(.4f,1),V.R.Range(200,460),.35f);
			Held(0,.060f*L*J,2300,.55f,1);Held(1,.030f*L*J,5600,.8f,1);Held(2,.040f*L,520+V.R.Range(-90,90),1.3f,1);break;
		}
	default:break;
	}
}
}
