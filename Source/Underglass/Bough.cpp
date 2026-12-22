#include "Bough.h"
#include "Jelly.h"
#include "Goo.h"
#include "Wet.h"
#include "Sound_.h"
#include "Bot.h"
#include "Underglass.h"
#include "ProceduralMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
#include "Kismet/GameplayStatics.h"

namespace TreeNs
{
static const float G=980.f, Alpha=1.4f, Beta=.018f, BreakMass=700.f;
static UStaticMesh* TM(const TCHAR* N){return LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Lanes/tree/%s.%s"),N,N),nullptr,LOAD_NoWarn|LOAD_Quiet);}
static UMaterialInterface* Mat(const TCHAR* Path){return LoadObject<UMaterialInterface>(nullptr,Path,nullptr,LOAD_NoWarn|LOAD_Quiet);}
static AJelly* Jel(const UObject* O){return Cast<AJelly>(UGameplayStatics::GetPlayerPawn(O,0));}
static float JMass(const AJelly* J){return J?25.f*J->Size*J->Size*J->Size:25.f;}
static FVector Bez(const FVector& A,const FVector& M,const FVector& B,float t){const FVector C=M*2-(A+B)*.5f;return A*(1-t)*(1-t)+C*2*t*(1-t)+B*t*t;}
// test bookkeeping
static double Frame=0,SumMs=0,MaxMs=0;static int32 Frames=0,Fallen=0,Top=-1;static float ZMax=-1e9f;static FVector NestAt(1e9f);

struct FStyle { float WideRoot=0; int32 Sides=28; float Ridge=.11f, Wide=1.f, Moss=1.f, Wear=0.f, Scar=-1e9f; FVector MossDir=FVector(-.6f,-.7f,.4f).GetSafeNormal(); };
/** A limb of bark: ridges, lumps and pores are real geometry; vertex colour carries wear, dirt, variation and moss. */
template<class FSegOf> static void Tube(FBark& B,const TArray<FVector>& C,const TArray<float>& Rd,const FStyle& S,float Seed,FSegOf SegOf,bool bCapEnd=true)
{
	const int32 N=C.Num(),Sd=S.Sides,Base=B.V.Num();TArray<FVector> Pos;Pos.SetNum(N*(Sd+1));TArray<float> Cr;Cr.SetNum(N*(Sd+1));float Arc=0;FVector Side=FVector::ZeroVector;TArray<float> Arcs;
	for(int32 i=0;i<N;i++)
	{
		if(i)Arc+=FVector::Dist(C[i],C[i-1]);Arcs.Add(Arc);const FVector T=(C[FMath::Min(i+1,N-1)]-C[FMath::Max(i-1,0)]).GetSafeNormal();
		if(Side.IsZero())Side=FVector::CrossProduct(FMath::Abs(T.Z)<.9f?FVector::UpVector:FVector::ForwardVector,T).GetSafeNormal();else Side=(Side-T*FVector::DotProduct(Side,T)).GetSafeNormal();
		const FVector Up=FVector::CrossProduct(T,Side).GetSafeNormal()*(FVector::DotProduct(FVector::CrossProduct(T,Side),FVector::UpVector)<0?-1.f:1.f);
		for(int32 j=0;j<=Sd;j++)
		{
			const float a=(j%Sd)*UE_TWO_PI/Sd;float cs=FMath::Cos(a),sn=FMath::Sin(a);
			const float wd=cs*FMath::Lerp(S.WideRoot>0?S.WideRoot:S.Wide,S.Wide,FMath::Clamp(i*2.5f/(N-1),0.f,1.f)),ht=sn>0?FMath::Min(sn,.86f):sn; // a little flat on top: somewhere to stand
			const FVector Dir=Side*cs+Up*sn;const FVector W=C[i]+Dir*Rd[i];
			const float n1=FMath::PerlinNoise3D(W*.011f+FVector(Seed)),n2=FMath::PerlinNoise3D(FVector(W.X*.045f,W.Y*.045f,W.Z*.045f)+FVector(Seed*3));
			const float fur=FMath::Abs(FMath::Sin(a*6.f+n1*5.f+FMath::PerlinNoise1D(Arc*.004f+Seed)*4.f));const float crev=1.f-FMath::Pow(fur,.35f);
			const float scar=FMath::Exp(-FMath::Square((W.Z-S.Scar+FMath::Sin(a*2)*25.f)/55.f));
			const float disp=1.f+(-crev*S.Ridge+n1*.13f+n2*.06f)*(1-scar*.8f)+scar*.17f+scar*.05f*FMath::Sin(a*23+W.Z*.09f);
			Pos[i*(Sd+1)+j]=C[i]+(Side*wd+Up*ht)*Rd[i]*disp;Cr[i*(Sd+1)+j]=crev*(1-scar);
		}
	}
	float U=0;for(int32 i=0;i<N;i++)
	{
		int32 Sg;float Ff;SegOf(i,Sg,Ff);U=Arcs[i];
		for(int32 j=0;j<=Sd;j++)
		{
			const int32 k=i*(Sd+1)+j;const FVector du=Pos[i*(Sd+1)+(j+1)%Sd]-Pos[i*(Sd+1)+(j+Sd-1)%Sd],dv=Pos[FMath::Min(i+1,N-1)*(Sd+1)+j]-Pos[FMath::Max(i-1,0)*(Sd+1)+j];
			FVector Nm=FVector::CrossProduct(dv,du).GetSafeNormal();if(FVector::DotProduct(Nm,Pos[k]-C[i])<0)Nm=-Nm;
			const float scar=FMath::Exp(-FMath::Square((Pos[k].Z-S.Scar)/60.f));
			FBarkVert V;V.P=Pos[k];V.N=Nm;V.Seg=Sg;V.F=Ff;B.V.Add(V);B.UV.Add(FVector2D(j*UE_TWO_PI*Rd[0]/Sd/100.f,U/100.f));
			const float moss=FMath::Clamp((float)FVector::DotProduct(Nm,S.MossDir)*1.5f-.25f+FMath::PerlinNoise3D(Pos[k]*.006f)*.7f,0.f,1.f);
			B.Col.Add(FLinearColor(FMath::Clamp(S.Wear+(1-Cr[k])*.18f+scar*.55f,0.f,1.f),Cr[k]*.55f,.5f+FMath::PerlinNoise3D(Pos[k]*.02f)*.5f,moss*S.Moss*(1-scar)));
			B.Tan.Add(FProcMeshTangent(du.GetSafeNormal(),false));
		}
	}
	for(int32 i=0;i<N-1;i++)for(int32 j=0;j<Sd;j++){const int32 a=Base+i*(Sd+1)+j,b=a+1,c=a+Sd+1,d=c+1;B.Tri.Append({a,c,b,b,c,d});}
	if(bCapEnd){const int32 i=N-1;int32 Sg;float Ff;SegOf(i,Sg,Ff);const FVector T=(C[i]-C[i-1]).GetSafeNormal();FBarkVert V;V.P=C[i]+T*Rd[i]*.5f;V.N=T;V.Seg=Sg;V.F=Ff;const int32 c=B.V.Add(V);B.UV.Add(FVector2D(0,0));B.Col.Add(FLinearColor(.7f,.2f,.5f,0));B.Tan.Add(FProcMeshTangent(1,0,0));const int32 r=Base+i*(Sd+1);for(int32 j=0;j<Sd;j++)B.Tri.Append({r+j,c,r+j+1});}
}
static void Section(UProceduralMeshComponent* M,int32 Sec,const FBark& B,bool bCollide,UMaterialInterface* Mt)
{
	TArray<FVector> V,N;V.Reserve(B.V.Num());N.Reserve(B.V.Num());for(const auto& v:B.V){V.Add(v.P);N.Add(v.N);}
	M->CreateMeshSection_LinearColor(Sec,V,B.Tri,N,B.UV,B.Col,B.Tan,bCollide,false);if(Mt)M->SetMaterial(Sec,Mt);
}
static UInstancedStaticMeshComponent* Ism(AActor* A,USceneComponent* At,const TCHAR* Name,bool bShadow=true)
{
	UStaticMesh* M=TM(Name);auto* I=NewObject<UInstancedStaticMeshComponent>(A);I->SetupAttachment(At);I->SetUsingAbsoluteLocation(true);I->SetUsingAbsoluteRotation(true);I->SetStaticMesh(M);I->SetCollisionEnabled(ECollisionEnabled::NoCollision);I->SetCastShadow(bShadow);I->SetMobility(EComponentMobility::Movable);I->RegisterComponent();return I;
}
static FTransform LeafT(FRandomStream& Rs,const FVector& At,const FVector& Out,float Scale)
{
	const FVector X=(Out+FVector((float)Rs.FRandRange(-.6f,.6f),(float)Rs.FRandRange(-.6f,.6f),(float)Rs.FRandRange(-.55f,.25f))).GetSafeNormal();
	const FVector Z=(FVector::UpVector+FVector((float)Rs.FRandRange(-.55f,.55f),(float)Rs.FRandRange(-.55f,.55f),0)).GetSafeNormal();
	return FTransform(FRotationMatrix::MakeFromXZ(X,Z).ToQuat(),At,FVector(Scale));
}
}
using namespace TreeNs;

float ABough::Lean=0;FVector ABough::LeanBase=FVector::ZeroVector;
FVector ABough::Leant(const FVector& Pt){if(Lean==0)return Pt;return LeanBase+FQuat(FVector(1,.3f,0).GetSafeNormal(),Lean).RotateVector(Pt-LeanBase);}
ABough* ABough::Find(const UWorld* W,int32 I){for(TActorIterator<ABough>It(const_cast<UWorld*>(W));It;++It)if(It->Id==I)return *It;return nullptr;}

ABough::ABough()
{
	PrimaryActorTick.bCanEverTick=true;RootComponent=CreateDefaultSubobject<USceneComponent>("Root");RootComponent->SetMobility(EComponentMobility::Movable);
	Skin=CreateDefaultSubobject<UProceduralMeshComponent>("Skin");Skin->SetupAttachment(RootComponent);Skin->SetUsingAbsoluteLocation(true);Skin->SetUsingAbsoluteRotation(true);Skin->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}
void ABough::Frac2Seg(float Fr,int32& I,float& F) const{const float x=FMath::Clamp(Fr,0.f,1.f)*NS;I=FMath::Min((int32)x,NS-1);F=x-I;}
FVector ABough::At(float Fr) const{int32 i;float f;Frac2Seg(Fr,i,f);return Leant(FMath::Lerp(P[i],P[i+1],f));}
FVector ABough::Vel(float Fr) const{int32 i;float f;Frac2Seg(Fr,i,f);return FMath::Lerp(PV[i],PV[i+1],f);}
float ABough::TopR(float Fr) const{return FMath::Lerp(R0,R1,Fr)*.86f;}
float ABough::Deflect() const{return Leant(Rest[NS]).Z-Leant(P[NS]).Z;}
float ABough::Energy() const{float E=0;for(int32 i=0;i<NS*2;i++)E+=.5f*K[i]*Q[i]*Q[i];return E;}
float ABough::Speed() const{float s=0;for(int32 i=1;i<=NS;i++)s=FMath::Max(s,(float)PV[i].Size());return s;}
void ABough::Kick(float Fr,const FVector& I){Load(At(Fr),I,.016f);bAwake=true;}

void ABough::BeginPlay()
{
	Super::BeginPlay();Lean=0;FRandomStream Rs(Id*977+13);
	// rest nodes: equally spaced by arc along the curve
	{TArray<FVector> S;TArray<float> L;float A=0;for(int i=0;i<=64;i++){S.Add(Bez(Root,Mid,End,i/64.f));if(i)A+=FVector::Dist(S[i],S[i-1]);L.Add(A);}int j=0;for(int i=0;i<=NS;i++){const float want=A*i/NS;while(j<63&&L[j+1]<want)j++;Rest[i]=FMath::Lerp(S[j],S[j+1],FMath::Clamp((want-L[j])/FMath::Max(1e-3f,L[j+1]-L[j]),0.f,1.f));}}
	float Sum=0;for(int i=0;i<=NS;i++){Rad[i]=FMath::Lerp(R0,R1,float(i)/NS);P[i]=Rest[i];PV[i]=FVector::ZeroVector;}
	// stiffness from radius^4, scaled so that 25 kg on the tip bends it exactly Sag
	{float C=0;for(int j=0;j<NS;j++){const float lever=FVector::Dist2D(Rest[j],Rest[NS]);C+=lever*lever/FMath::Pow(Rad[j],4.f);}const float E=25*G*C/FMath::Max(10.f,Sag);for(int j=0;j<NS;j++){K[j*2]=E*FMath::Pow(Rad[j],4.f);K[j*2+1]=K[j*2]*1.8f;}}
	for(int i=1;i<=NS;i++)Sum+=Rad[i]*Rad[i];for(int i=1;i<=NS;i++)Mass[i]=14.f*Rad[i]*Rad[i]/Sum;Mass[NS]+=2;
	Fk();Grow();Pose();
}

void ABough::Grow()
{
	FRandomStream Rs(Id*7919+5);const FVector Axis=(Rest[NS]-Rest[0]).GetSafeNormal();
	// the limb itself
	{TArray<FVector> C;TArray<float> Rd;const int n=68;for(int i=0;i<=n;i++){const float f=float(i)/n;int32 s;float t;Frac2Seg(f,s,t);FVector p=FMath::Lerp(Rest[s],Rest[s+1],t);C.Add(p);float r=FMath::Lerp(R0,R1,f);r*=1+.55f*FMath::Exp(-f*16);   // collar where it leaves the trunk
			for(int k=0;k<4;k++){const float at=.13f+.22f*k+.05f*FMath::Sin(Id*3.f+k*7);r*=1+.16f*FMath::Exp(-FMath::Square((f-at)/.016f));}Rd.Add(r);}
		FStyle S;S.Sides=22;S.Wide=1.32f;S.WideRoot=1.0f;Tube(Bark,C,Rd,S,Id*3.7f,[&](int i,int32& s,float& t){Frac2Seg(float(i)/n,s,t);});}
	for(int i=0;i<NS;i++)Caps.Add({i,Rest[i],Rest[i+1],FMath::Lerp(Rad[i],Rad[i+1],.5f)*1.32f,FMath::Lerp(Rad[i],Rad[i+1],.5f)});
	// twigs: along the limb, and a fan at the end that makes a seat
	struct FT{float Fr;FVector Dir;float Len,Rd;bool Solid;};TArray<FT> Tw;const FVector Sd=FVector::CrossProduct(FVector::UpVector,Axis).GetSafeNormal();
	for(int k=0;k<5;k++){const float f=.3f+.6f*(k+(float)Rs.FRandRange(-.2f,.2f))/5;const float sg=k%2?1.f:-1.f;Tw.Add({f,(Sd*sg+Axis*.55f+FVector(0,0,(float)Rs.FRandRange(-.12f,.34f))).GetSafeNormal(),(float)Rs.FRandRange(230.f,430.f),15,true});}
	for(int k=0;k<4;k++){const float a=(k-1.5f)*.55f;Tw.Add({1.f,(FQuat(FVector::UpVector,a).RotateVector(Axis*FVector(1,1,0)).GetSafeNormal()+FVector(0,0,(float)Rs.FRandRange(.26f,.46f))).GetSafeNormal(),(float)Rs.FRandRange(150.f,270.f),17,true});}
	TArray<TPair<FVector,FVector>> Spots;TArray<int32> SpotSeg;TArray<float> SpotF;
	for(int k=0;k<Tw.Num();k++)
	{
		const FT& T=Tw[k];int32 s;float t;Frac2Seg(T.Fr,s,t);const FVector A=FMath::Lerp(Rest[s],Rest[s+1],t);TArray<FVector> C;TArray<float> Rd;FVector p=A,d=T.Dir;
		for(int i=0;i<=7;i++){C.Add(p);Rd.Add(FMath::Lerp(T.Rd,4.f,i/7.f)*(i%2?1.18f:1.f));d=(d+FVector((float)Rs.FRandRange(-.16f,.16f),(float)Rs.FRandRange(-.16f,.16f),(float)Rs.FRandRange(-.1f,.13f))).GetSafeNormal();p+=d*T.Len/7;}
		FStyle S;S.Sides=9;S.Ridge=.07f;S.Moss=.35f;Tube(Bark,C,Rd,S,Id*11.f+k,[&](int,int32& a,float& b){a=s;b=t;});
		if(T.Solid)Caps.Add({s,A,C[5],T.Rd*1.5f,T.Rd});
		for(int i=2;i<=7;i++){Spots.Add({C[i],(C[i]-C[i-1]).GetSafeNormal()});SpotSeg.Add(s);SpotF.Add(t);}
	}
	// bark tube material and the wire grown into it
	Section(Skin,0,Bark,false,Mat(TEXT("/Game/Lanes/tree/MI_tree_bark.MI_tree_bark")));
	if(bWire)
	{
		int32 s;float t;Frac2Seg(.16f,s,t);const FVector C0=FMath::Lerp(Rest[s],Rest[s+1],t),T=(Rest[s+1]-Rest[s]).GetSafeNormal(),A=FVector::CrossProduct(FVector::UpVector,T).GetSafeNormal(),B=FVector::CrossProduct(T,A);const float r=FMath::Lerp(R0,R1,.16f);
		if(TM(TEXT("SM_WireLabel"))){auto* I=Ism(this,RootComponent,TEXT("SM_WireLabel"));Isms.Add(I);const FQuat Qw=FRotationMatrix::MakeFromXZ(T,B*(B.Z<0?-1:1)).ToQuat();const FTransform X(Qw,C0,FVector(r*1.04f/60.f));Ride.Add({X,s,t,Isms.Num()-1,I->AddInstance(X,true)});}
	}
	// leaves and blossom
	const int32 Li=Isms.Add(Ism(this,RootComponent,TEXT("SM_LemonLeafA")));Isms.Add(Ism(this,RootComponent,TEXT("SM_LemonLeafB")));const int32 Bi=Isms.Add(Ism(this,RootComponent,TEXT("SM_LemonBlossom")));
	for(int k=0;k<Leaves;k++){const int i=Rs.RandHelper(Spots.Num());const FVector At_=Spots[i].Key+Spots[i].Value*(float)Rs.FRandRange(-30.f,30.f);const FVector Out=(Spots[i].Value*.6f+Sd*(float)Rs.FRandRange(-1.f,1.f)+Axis*(float)Rs.FRandRange(-.3f,.6f)).GetSafeNormal();const FTransform X=LeafT(Rs,At_,Out,(float)Rs.FRandRange(.62f,1.12f));const int32 Kd=Li+(k%2);Ride.Add({X,SpotSeg[i],SpotF[i],Kd,Isms[Kd]->AddInstance(X,true)});}
	for(int k=0;k<Blossoms;k++){const int i=Rs.RandHelper(Spots.Num());const FTransform X(FRotator((float)Rs.FRandRange(-35.f,35.f),(float)Rs.FRandRange(0.f,360.f),(float)Rs.FRandRange(-35.f,35.f)).Quaternion(),Spots[i].Key+FVector((float)Rs.FRandRange(-25.f,25.f),(float)Rs.FRandRange(-25.f,25.f),(float)Rs.FRandRange(10.f,40.f)),FVector((float)Rs.FRandRange(.8f,1.15f)));Ride.Add({X,SpotSeg[i],SpotF[i],Bi,Isms[Bi]->AddInstance(X,true)});}
	// fruit on dry stalks
	for(float Fr:Fruit)
	{
		const bool Ripe=Fr>0;const float f=FMath::Abs(Fr);UStaticMesh* M=TM(Ripe?TEXT("SM_Lemon"):TEXT("SM_Fruitlet"));if(!M)continue;const float Ms_=Ripe?8.f:1.2f;
		ALemon* L=GetWorld()->SpawnActorDeferred<ALemon>(ALemon::StaticClass(),FTransform(Rest[0]));L->Mesh->SetStaticMesh(M);L->Mass=Ms_;L->Stuff="wood";L->bFixed=true;L->bRipe=Ripe;L->Tags.Add("Hold");L->FinishSpawning(FTransform(FRotator(0,(float)Rs.FRandRange(0.f,360.f),0),At(f)));
		const int32 H=Hang.Add({L,f,0,Ripe?(float)Rs.FRandRange(520.f,760.f):900,Ms_,FVector2D::ZeroVector,FVector2D::ZeroVector,true});L->Knocked=[this,H](const FVector& V,float S){Drop(H,FVector(0,0,-40));};
	}
	// collision that rides the rods
	UStaticMesh* Seg=TM(TEXT("SM_BoughSeg"));if(!Seg){UE_LOG(LogUG,Error,TEXT("tree: SM_BoughSeg missing, run Tools/lanes/tree_import.py"));return;}
	for(int k=0;k<Caps.Num();k++)
	{
		auto* C=NewObject<UStaticMeshComponent>(this);C->SetStaticMesh(Seg);C->SetMobility(EComponentMobility::Movable);C->SetupAttachment(RootComponent);C->SetUsingAbsoluteLocation(true);C->SetUsingAbsoluteRotation(true);C->SetUsingAbsoluteScale(true);
		C->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);C->SetCollisionObjectType(ECC_WorldDynamic);C->SetCollisionResponseToAllChannels(ECR_Block);C->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);C->SetGenerateOverlapEvents(false);C->SetVisibility(false);C->SetCastShadow(false);
		C->SetWorldScale3D(FVector((FVector::Dist(Caps[k].A,Caps[k].B)+14)/100.f,Caps[k].Wd/50.f,Caps[k].Ht/50.f));C->RegisterComponent();CapC.Add(C);
	}
}

void ABough::Fk()
{
	FQuat Rp=FQuat::Identity;const FVector D0=(Rest[1]-Rest[0]).GetSafeNormal();if(BreakA!=0)Rp=FQuat(FVector::CrossProduct(FVector::UpVector,(Rest[NS]-Rest[0])).GetSafeNormal(),BreakA);P[0]=Rest[0];
	for(int j=0;j<NS;j++){const FVector d=(Rest[j+1]-Rest[j]).GetSafeNormal(),a1=FVector::CrossProduct(FVector::UpVector,d).GetSafeNormal(),a2=FVector::CrossProduct(d,a1);const FQuat q1(a1,Q[j*2]),q2(a2,Q[j*2+1]);Ax[j*2]=Rp.RotateVector(a1);Ax[j*2+1]=Rp.RotateVector(q1.RotateVector(a2));Rp=Rp*q1*q2;R[j]=Rp;P[j+1]=P[j]+Rp.RotateVector(Rest[j+1]-Rest[j]);}
}

void ABough::Step(float H)
{
	const int n=NS*2;double M[NS*2][NS*2]={},b[NS*2]={};FVector Jc[NS*2];
	auto Add=[&](int32 Seg,const FVector& X,float Ms_,const FVector& Fo)
	{
		const int m=(Seg+1)*2;for(int a=0;a<m;a++)Jc[a]=FVector::CrossProduct(Ax[a],X-P[a/2]);
		for(int a=0;a<m;a++){for(int c=0;c<=a;c++){const double d=FVector::DotProduct(Jc[a],Jc[c]);M[a][c]+=Ms_*d;}b[a]+=H*FVector::DotProduct(Jc[a],Fo);}
	};
	for(int i=1;i<=NS;i++)Add(i-1,P[i],Mass[i],FVector(0,0,Anti[i]));
	if(LoadM>0){int32 s;float t;Frac2Seg(LoadFr,s,t);const FVector X=FMath::Lerp(P[s],P[s+1],t);Add(s,X,LoadM,LoadF);}
	// M v before the contact rows are added
	double Mv[NS*2];for(int a=0;a<n;a++){double s=0;for(int c=0;c<n;c++)s+=(c<=a?M[a][c]:M[c][a])*W[c];Mv[a]=s;}
	// the ground: a stiff damped plane under each node that has found one, solved implicitly
	for(int i=2;i<=NS;i++)if(bFloor[i])
	{
		const float Dep=Floor[i].Z-(P[i].Z-Rad[i]*.8f);if(Dep<=0)continue;const float Kp=9000,Cp=700;const int m=i*2;double Jz[NS*2];for(int a=0;a<m;a++)Jz[a]=FVector::CrossProduct(Ax[a],P[i]-P[a/2]).Z;
		for(int a=0;a<m;a++){for(int c=0;c<=a;c++)M[a][c]+=(H*H*Kp+H*Cp)*Jz[a]*Jz[c];b[a]+=H*Jz[a]*Kp*Dep;}
	}
	for(int a=0;a<n;a++){b[a]+=Mv[a]-H*K[a]*Q[a];for(int c=0;c<=a;c++){double v=M[a][c];M[a][c]=v*(1+H*Alpha);}M[a][a]+=(H*H+H*Beta)*K[a]+1.0;}
	// Cholesky, lower triangle
	for(int i=0;i<n;i++){for(int j=0;j<=i;j++){double s=M[i][j];for(int k=0;k<j;k++)s-=M[i][k]*M[j][k];M[i][j]=i==j?FMath::Sqrt(FMath::Max(s,1e-6)):s/M[j][j];}}
	for(int i=0;i<n;i++){double s=b[i];for(int k=0;k<i;k++)s-=M[i][k]*b[k];b[i]=s/M[i][i];}
	for(int i=n-1;i>=0;i--){double s=b[i];for(int k=i+1;k<n;k++)s-=M[k][i]*b[k];b[i]=s/M[i][i];}
	for(int a=0;a<n;a++){W[a]=FMath::Clamp((float)b[a],-9.f,9.f);Q[a]+=H*W[a];if(FMath::Abs(Q[a])>.42f){Q[a]=FMath::Clamp(Q[a],-.42f,.42f);W[a]=0;}if(!FMath::IsFinite(Q[a])){Q[a]=W[a]=0;UE_LOG(LogUG,Error,TEXT("tree: bough %d went non-finite"),Id);}}
	Fk();
}

FQuat ABough::SkinRot(int32 S,float F) const
{
	if(F<.5f&&S>0)return FQuat::Slerp(R[S],R[S-1],.5f-F);if(F>.5f&&S<NS-1)return FQuat::Slerp(R[S],R[S+1],F-.5f);return R[S];
}
FVector ABough::Skinned(int32 S,float F,const FVector& Pt) const
{
	const FVector A=P[S]+R[S].RotateVector(Pt-Rest[S]);
	if(F<.5f&&S>0)return Leant(FMath::Lerp(A,P[S-1]+R[S-1].RotateVector(Pt-Rest[S-1]),.5f-F));
	if(F>.5f&&S<NS-1)return Leant(FMath::Lerp(A,P[S+1]+R[S+1].RotateVector(Pt-Rest[S+1]),F-.5f));
	return Leant(A);
}

void ABough::Pose()
{
	float Mv=0;for(int i=1;i<=NS;i++)Mv=FMath::Max(Mv,(float)FVector::DistSquared(Leant(P[i]),Posed[i]));if(Mv<.5f)return;for(int i=0;i<=NS;i++)Posed[i]=Leant(P[i]);
	// bones once, then every vertex is two multiplies and a blend
	FMatrix Bm[NS];FVector Bt[NS];for(int i=0;i<NS;i++){Bm[i]=FRotationMatrix::Make(R[i]);Bt[i]=P[i]-Bm[i].TransformVector(Rest[i]);}
	const FQuat Ql=Lean==0?FQuat::Identity:FQuat(FVector(1,.3f,0).GetSafeNormal(),Lean);
	auto Put=[&](int32 S,float F,const FVector& Pt,const FVector* Nin,FVector& Out,FVector* Nout)
	{
		int32 O=S;float w=0;if(F<.5f&&S>0){O=S-1;w=.5f-F;}else if(F>.5f&&S<NS-1){O=S+1;w=F-.5f;}
		FVector A=Bm[S].TransformVector(Pt)+Bt[S];if(w>0)A+=(Bm[O].TransformVector(Pt)+Bt[O]-A)*w;Out=Lean==0?A:LeanBase+Ql.RotateVector(A-LeanBase);
		if(Nin){FVector Nn=Bm[S].TransformVector(*Nin);if(w>0)Nn+=(Bm[O].TransformVector(*Nin)-Nn)*w;*Nout=Lean==0?Nn:Ql.RotateVector(Nn);}
	};
	VBuf.SetNumUninitialized(Bark.V.Num());NBuf.SetNumUninitialized(Bark.V.Num());
	for(int32 i=0;i<Bark.V.Num();i++){const FBarkVert& v=Bark.V[i];Put(v.Seg,v.F,v.P,&v.N,VBuf[i],&NBuf[i]);}
	Skin->UpdateMeshSection_LinearColor(0,VBuf,NBuf,TArray<FVector2D>(),TArray<FLinearColor>(),TArray<FProcMeshTangent>(),false);
	TArray<TArray<FTransform>> X;X.SetNum(Isms.Num());for(const FRide& r:Ride){FVector L;Put(r.Seg,r.F,r.Rel.GetLocation(),nullptr,L,nullptr);X[r.Kind].Add(FTransform(FQuat(r.Axis,r.A)*Ql*R[r.Seg]*r.Rel.GetRotation(),L,r.Gone?FVector::ZeroVector:r.Rel.GetScale3D()));}
	for(int k=0;k<Isms.Num();k++)if(X[k].Num())Isms[k]->BatchUpdateInstancesTransforms(0,X[k],true,true,true);
	for(int k=0;k<CapC.Num();k++){const FCap& c=Caps[k];FVector A,B;Put(c.Seg,.5f,c.A,nullptr,A,nullptr);Put(c.Seg,.5f,c.B,nullptr,B,nullptr);const FVector Xa=(B-A).GetSafeNormal();CapC[k]->SetWorldLocationAndRotation(A-Xa*7,FRotationMatrix::MakeFromXZ(Xa,R[c.Seg].RotateVector(FVector::UpVector)).ToQuat());}
}

int32 ABough::NearestSeg(const FVector& Pt,float& Fr) const
{
	int32 Best=0;float D=1e12f;for(int i=0;i<NS;i++){const FVector A=Leant(P[i]),B=Leant(P[i+1]),AB=B-A;const float t=FMath::Clamp((float)(FVector::DotProduct(Pt-A,AB)/AB.SizeSquared()),0.f,1.f);const float d=FVector::DistSquared(Pt,A+AB*t);if(d<D){D=d;Best=i;Fr=(i+t)/NS;}}return Best;
}
void ABough::Load(const FVector& Pt,const FVector& I,float Dt){Imp+=I;const float w=I.Size();ImpP+=Pt*w;ImpW+=w;bAwake=true;}
FVector ABough::SurfaceVelocity(const FVector& Pt) const
{
	float Fr=0;NearestSeg(Pt,Fr);FVector V=Vel(Fr);if(BreakW!=0)V+=FVector::CrossProduct(FVector::CrossProduct(FVector::UpVector,(Rest[NS]-Rest[0])).GetSafeNormal()*BreakW,Pt-Rest[0]);
	// never more than the limb's stored and moving energy could give the body on it
	double Ke=0;for(int i=1;i<=NS;i++)Ke+=.5*Mass[i]*PV[i].SizeSquared();const float Max=FMath::Sqrt(2*(Energy()+Ke)/JMass(Jel(this)))+140;return V.GetClampedToMaxSize(Max);
}
// leaves are things: push through them and they bend, spring back and rustle; slam through and a few tear off
void ABough::Brush(float Dt)
{
	AJelly* j=J.Get();RustleCool-=Dt;if(!j)return;const FVector C=j->Com();const float Br=50*j->Size,Sp=j->Vel().Size();
	const bool Near=FMath::PointDistToSegment(C,Rest[0],Rest[NS])<700+Br;const FQuat Ql=Lean==0?FQuat::Identity:FQuat(FVector(1,.3f,0).GetSafeNormal(),Lean);
	for(FRide& r:Ride)
	{
		if(r.Gone||r.Kind>=Isms.Num()-1)continue;const bool Moving=r.A!=0||r.AV!=0;if(!Near&&!Moving)continue;
		const FVector Base=Skinned(r.Seg,r.F,r.Rel.GetLocation()),Fwd=Ql*R[r.Seg]*r.Rel.GetRotation().GetForwardVector(),Lm=Base+Fwd*55;
		const bool Hit=Near&&FVector::DistSquared(Lm,C)<FMath::Square(Br+45);if(!Hit&&!Moving)continue;
		if(Hit)
		{
			FVector Hx=FVector::CrossProduct(Fwd,(Lm-C).GetSafeNormal()).GetSafeNormal();if(!Hx.IsZero()){if(!Moving)r.Axis=Hx;const float Sg=FVector::DotProduct(Hx,r.Axis)<0?-1.f:1.f;r.AV+=Sg*(9.f+Sp*.03f)*Dt*8;}
			if(RustleCool<=0&&Sp>120){RustleCool=.16f;UGSound(this,"leaf_brush",Lm,FMath::Clamp(Sp/900,.12f,.8f),(float)FMath::FRandRange(.9f,1.25f));}
			if(Sp>750&&Torn<12&&FMath::FRand()<.08f)if(auto* L=ALitter::Get(GetWorld())){Torn++;r.Gone=true;L->Add(FMath::RandRange(0,2),FTransform(r.Rel.GetRotation(),Lm,FVector(.8f)),j->Vel()*.3f,FMath::VRand()*4);}
		}
		r.AV+=(-90*r.A-6*r.AV)*Dt;r.A=FMath::Clamp(r.A+r.AV*Dt,-.95f,.95f);if(!Hit&&FMath::Abs(r.A)<.008f&&FMath::Abs(r.AV)<.08f)r.A=r.AV=0;
		Isms[r.Kind]->UpdateInstanceTransform(r.Idx,FTransform(FQuat(r.Axis,r.A)*Ql*R[r.Seg]*r.Rel.GetRotation(),Base,r.Gone?FVector::ZeroVector:r.Rel.GetScale3D()),true,true,true);
	}
}

void ABough::Struck(const FVector& Pt,const FVector& V,float S,bool F)
{
	bAwake=true;if(S<140)return;float Fr=0;NearestSeg(Pt,Fr);if(S>260){LandT=0;SettleT=0;}
	if(Cool<=0){Cool=.25f;UGSound(this,"leaf_brush",Pt,FMath::Clamp(S/900,.2f,1.f));UGSound(this,"thud_wood",Pt,FMath::Clamp(S/1100,.15f,.9f),.7f);if(S>300)Shake(Pt,S);if(auto* Go=AGoo::Get(GetWorld()))if(S>350)Go->Dust(Pt,FVector::UpVector,S*.4f,5,16,FLinearColor(.34f,.27f,.18f));}
	for(int i=0;i<Hang.Num();i++)if(Hang[i].On&&S>430&&FVector::Dist(At(Hang[i].Frac),Pt)<260)Drop(i,V*.2f);
}
void ABough::Shake(const FVector& Pt,float S)
{
	auto* L=ALitter::Get(GetWorld());if(!L)return;L->Gust(Pt,380,S*.45f);int32 Want=FMath::Clamp((int32)(S/220),1,6);static int32 Shed=0;
	for(FRide& r:Ride){if(Want<=0||Shed>110)break;if(r.Gone||r.Kind!=Isms.Num()-1||FVector::Dist(Skinned(r.Seg,r.F,r.Rel.GetLocation()),Pt)>800)continue;
		const FVector At_=Skinned(r.Seg,r.F,r.Rel.GetLocation());for(int k=0;k<3;k++){L->Add(3+k,FTransform(FRotator(FMath::FRandRange(-40.f,40.f),FMath::FRandRange(0.f,360.f),0),At_,FVector(.55f)),FVector(FMath::FRandRange(-90.f,90.f),FMath::FRandRange(-90.f,90.f),FMath::FRandRange(-20.f,120.f)),FMath::VRand()*FMath::FRandRange(2.f,7.f));Shed++;}
		r.Gone=true;FTransform X=r.Rel;X.SetScale3D(FVector::ZeroVector);Isms[r.Kind]->UpdateInstanceTransform(r.Idx,X,true,true,true);Want--;}
}
void ABough::Drop(int32 I,const FVector& V)
{
	FHang& h=Hang[I];if(!h.On)return;h.On=false;int32 s;float t;Frac2Seg(h.Frac,s,t);Anti[s+1]+=h.M*G;bAwake=true;Fallen++;
	if(h.L.IsValid()){h.L->Fall(Vel(h.Frac)*.8f+V);UGSound(this,"leaf_brush",h.L->GetActorLocation(),.8f,1.3f);}
}
void ABough::Ground()
{
	FCollisionQueryParams Qp(SCENE_QUERY_STAT(BoughFloor),false,this);const FCollisionObjectQueryParams Ob(ECC_WorldStatic);
	for(int i=2;i<=NS;i++){const FVector c=Leant(P[i]);FHitResult Hr;const float Top_=FMath::Max(c.Z,Leant(Rest[i]).Z-Rad[i]-30);if(bFloor[i]&&FVector::Dist2D(c,Floor[i])<90&&c.Z<Floor[i].Z+200)continue;bFloor[i]=false;
		if(GetWorld()->LineTraceSingleByObjectType(Hr,FVector(c.X,c.Y,Top_),FVector(c.X,c.Y,c.Z-Rad[i]-90),Ob,Qp)&&!Hr.bStartPenetrating&&Hr.ImpactNormal.Z>.5f){bFloor[i]=true;Floor[i]=Hr.ImpactPoint;}}
}
void ABough::Break()
{
	bBroken=true;bAwake=true;const FVector Axis=FVector::CrossProduct(FVector::UpVector,(Rest[NS]-Rest[0])).GetSafeNormal();
	// swing down on the hinge of bark until something holds it
	FCollisionQueryParams Qp(SCENE_QUERY_STAT(BoughBreak),false,this);const FCollisionObjectQueryParams Ob(ECC_WorldStatic);float Good=FMath::DegreesToRadians(7.f);
	for(float a=Good;a<1.25f;a+=.025f){const FQuat q(Axis,a);bool Hit=false;for(int i=3;i<=NS&&!Hit;i++){const FVector p=Rest[0]+q.RotateVector(Rest[i]-Rest[0]),o=Rest[0]+FQuat(Axis,a-.025f).RotateVector(Rest[i]-Rest[0]);FHitResult Hr;Hit=GetWorld()->LineTraceSingleByObjectType(Hr,o+FVector(0,0,Rad[i]*.4f),p-FVector(0,0,Rad[i]*.6f),Ob,Qp)&&Hr.ImpactNormal.Z>.3f;}if(Hit)break;Good=a;}
	BreakTo=Good;BreakW=.25f;
	// pale torn wood at the hinge
	{FBark Sp;FRandomStream Rs(Id+404);const FVector d=(Rest[1]-Rest[0]).GetSafeNormal(),a1=Axis,up=FVector::CrossProduct(d,a1)*(FVector::CrossProduct(d,a1).Z<0?-1:1);
		for(int k=0;k<22;k++){const float a=(float)Rs.FRandRange(0.f,6.283f);const FVector o=Rest[0]+d*(float)Rs.FRandRange(40.f,130.f)+(a1*FMath::Cos(a)+up*FMath::Abs(FMath::Sin(a)))*R0*(float)Rs.FRandRange(.4f,1.f);const FVector e=o+(d*(float)Rs.FRandRange(-.4f,.4f)+up*(float)Rs.FRandRange(.5f,1.f)+a1*(float)Rs.FRandRange(-.3f,.3f)).GetSafeNormal()*(float)Rs.FRandRange(50.f,150.f);TArray<FVector> C={o,FMath::Lerp(o,e,.6f),e};TArray<float> Rd={(float)Rs.FRandRange(7.f,15.f),6,.6f};FStyle S;S.Sides=4;S.Ridge=0;S.Moss=0;S.Wear=1;Tube(Sp,C,Rd,S,k,[](int,int32& s,float& f){s=0;f=0;},false);}
		Section(Skin,1,Sp,false,Mat(TEXT("/Game/Lanes/tree/MI_tree_splinter.MI_tree_splinter")));}
	UGSound(this,"thud_wood",At(.1f),1,.35f);UGSound(this,"thud_wood",At(.3f),1,.55f);UGSound(this,"leaf_brush",At(.7f),1,.6f);
	if(auto* Go=AGoo::Get(GetWorld()))Go->Dust(Rest[0]+FVector(0,0,R0),FVector::UpVector,700,26,34,FLinearColor(.55f,.42f,.24f));
	if(auto* L=ALitter::Get(GetWorld())){for(int k=0;k<60;k++){const FVector a=At(FMath::FRandRange(.2f,1.f))+FVector(FMath::FRandRange(-350.f,350.f),FMath::FRandRange(-350.f,350.f),FMath::FRandRange(0.f,700.f));L->Add(k%6,FTransform(FRotator(FMath::FRandRange(-60.f,60.f),FMath::FRandRange(0.f,360.f),0),a,FVector(k%6<3?.6f:.55f)),FVector(FMath::FRandRange(-60.f,60.f),FMath::FRandRange(-60.f,60.f),0),FMath::VRand()*4);}}
	for(int i=0;i<Hang.Num();i++)if(Hang[i].On&&Hang[i].M>5)Drop(i,FVector(0,0,-60));
	Lean=.045f;for(TActorIterator<ABough>It(GetWorld());It;++It){It->bAwake=true;}
}

void ABough::Tick(float Dt)
{
	Super::Tick(Dt);const double T0=FPlatformTime::Seconds();Dt=FMath::Clamp(Dt,.001f,.033f);Cool-=Dt;CreakCool-=Dt;
	if(!bBound){if(AJelly* j=Jel(this)){bBound=true;J=j;AddTickPrerequisiteActor(j);j->OnEvent.AddWeakLambda(this,[this](const FJellyEvent& E)
		{
			if((E.Kind!=FJellyEvent::Jump&&E.Kind!=FJellyEvent::Launch)||TouchAge>.12f||bBroken||!J.IsValid())return;
			// the throw: what the bent wood is holding goes into the body that leaves it
			float Ke=0;for(int i=1;i<=NS;i++)if(PV[i].Z>0)Ke+=.5f*Mass[i]*PV[i].SizeSquared();const float Es=Energy()+Ke,m=JMass(J.Get());const float Def=Rest[FMath::Clamp((int)(TouchFrac*NS),0,NS)].Z-P[FMath::Clamp((int)(TouchFrac*NS),0,NS)].Z;if(Def<50)return;
			const float S=FMath::Max(500.f,E.Power),Extra=FMath::Min(FMath::Sqrt(S*S+2*Es/m)-S,750.f);if(Extra<20)return;J->Kick(FVector(0,0,Extra));for(int a=0;a<NS*2;a++){Q[a]*=.35f;W[a]*=.35f;}UGSound(this,"launch",J->Com(),FMath::Clamp(Extra/500,.2f,1.f),.8f);Shake(J->Com(),500);
		});}}
	AJelly* j=J.Get();
	// loads gathered from the jelly this frame
	if(ImpW>0&&j){const float m=JMass(j);const FVector I=Imp.GetClampedToMaxSize(m*FMath::Max(300.f,(float)j->Vel().Size()*1.1f));NearestSeg(ImpP/ImpW,LoadFr);LoadF=I/Dt;LoadM=m;TouchAge=0;TouchFrac=LoadFr;}
	else{TouchAge+=Dt;LoadF=FVector::ZeroVector;if(TouchAge>.07f)LoadM=0;}
	Imp=ImpP=FVector::ZeroVector;ImpW=0;
	if(!bBroken&&LoadM>BreakMass&&TouchAge==0&&Deflect()>Sag*1.2f)Break();
	Brush(Dt);
	if(!bAwake){Ms=0;return;}
	if(bBroken)
	{
		// hinge fall, one bounce, then it is part of the landscape
		BreakW+=2.4f*Dt;BreakA+=BreakW*Dt;if(BreakA>=BreakTo){BreakA=BreakTo;if(BreakW>.3f){UGSound(this,"thud_wood",At(.8f),1,.5f);if(auto* Go=AGoo::Get(GetWorld()))Go->Dust(At(.9f),FVector::UpVector,500,16,30);BreakW*=-.22f;}else BreakW=0;}
		for(int a=0;a<NS*2;a++){Q[a]*=FMath::Exp(-7*Dt);W[a]=0;}for(int i=0;i<=NS;i++)PV[i]=FVector::ZeroVector;Fk();Pose();if(BreakW==0&&FMath::Abs(Q[0])<.002f&&Lean!=0){for(int a=0;a<NS*2;a++)Q[a]=0;Fk();Pose();bAwake=false;}
	}
	else
	{
		static uint32 Fc=0;if(Deflect()>25||LoadM>0){if((++Fc&1)==0)Ground();}
		const float h=Dt/3;for(int s=0;s<3;s++)Step(h);
		for(int i=0;i<=NS;i++){FVector v=FVector::ZeroVector;for(int a=0;a<i*2;a++)v+=FVector::CrossProduct(Ax[a]*W[a],P[i]-P[a/2]);PV[i]=v;}
		Pose();
		const float Sp=Speed();MaxDef=FMath::Max(MaxDef,Deflect());
		if(LandT>=0){LandT+=Dt;if(Sp>45)SettleT=LandT;if(LandT>SettleT+.5f){LandT=-1;}}
		if(PV[NS].Z*LastTipVz<0&&Sp>90&&CreakCool<=0){CreakCool=.3f;UGSound(this,"thud_wood",At(.15f),FMath::Clamp(Sp/1400,.08f,.5f),.42f);}LastTipVz=PV[NS].Z;
		for(int i=0;i<Hang.Num();i++){FHang& g=Hang[i];if(g.On&&Vel(g.Frac).Size()>g.Thr)Drop(i,FVector::ZeroVector);}
		if(LoadM==0&&Sp<4){Still+=Dt;if(Still>1){bAwake=false;Still=0;float E=0;for(int i=0;i<=NS;i++)E=FMath::Max(E,(float)FVector::Dist(P[i],Rest[i]));if(E<6){for(int a=0;a<NS*2;a++)Q[a]=W[a]=0;Fk();Pose();}for(int a=0;a<NS*2;a++)W[a]=0;for(int i=0;i<=NS;i++)PV[i]=FVector::ZeroVector;}}else Still=0;
	}
	// fruit follows, swinging a little on its stalk
	for(FHang& g:Hang){if(!g.On||!g.L.IsValid())continue;const FVector v=Vel(g.Frac);g.SwV+=(-g.Sw*30.f-g.SwV*2.2f-FVector2D(v.X,v.Y)*.012f-FVector2D(v.Z*.004f,0))*Dt;g.Sw+=g.SwV*Dt;g.Sw=g.Sw.ClampAxes(-.5f,.5f);
		const FVector at=At(g.Frac)-FVector(0,0,TopR(g.Frac)*.8f);g.L->SetActorLocationAndRotation(at,FQuat(FVector(1,0,0),g.Sw.X)*FQuat(FVector(0,1,0),g.Sw.Y)*FQuat(FVector::UpVector,g.Frac*17));}
	Ms=(FPlatformTime::Seconds()-T0)*1000;Frame+=Ms;
}

// ---- trunk
ATreeTrunk::ATreeTrunk(){PrimaryActorTick.bCanEverTick=true;RootComponent=CreateDefaultSubobject<USceneComponent>("Root");RootComponent->SetMobility(EComponentMobility::Movable);Skin=CreateDefaultSubobject<UProceduralMeshComponent>("Skin");Skin->SetupAttachment(RootComponent);Skin->SetUsingAbsoluteLocation(true);Skin->SetUsingAbsoluteRotation(true);}
void ATreeTrunk::BeginPlay()
{
	Super::BeginPlay();Fallen=0;Frame=SumMs=MaxMs=0;Frames=0;Top=-1;ZMax=-1e9f;if(Spine.Num()<2)return;ABough::LeanBase=Spine[0];FRandomStream Rs(91);
	FBark B;{TArray<FVector> C;TArray<float> Rd;for(int i=0;i<Spine.Num()-1;i++){const int n=24;for(int k=0;k<n;k++){const float t=float(k)/n;C.Add(FMath::CubicInterp(Spine[i],(Spine[FMath::Min(i+1,Spine.Num()-1)]-Spine[FMath::Max(i-1,0)])*.5f,Spine[i+1],(Spine[FMath::Min(i+2,Spine.Num()-1)]-Spine[i])*.5f,t));Rd.Add(FMath::Lerp(Radii[i],Radii[i+1],t));}}C.Add(Spine.Last());Rd.Add(Radii.Last());
		for(int i=0;i<C.Num();i++){const float f=float(i)/(C.Num()-1);Rd[i]*=1+.6f*FMath::Exp(-f*22);}
		FStyle S;S.Sides=44;S.Ridge=.13f;S.Scar=Spine[0].Z+1500;Tube(B,C,Rd,S,1.3f,[](int,int32& s,float& f){s=0;f=0;});
		// root flare
		for(int k=0;k<6;k++){const float a=k*1.047f+(float)Rs.FRandRange(-.3f,.3f);const FVector d(FMath::Cos(a),FMath::Sin(a),0);TArray<FVector> Cr={Spine[0]+FVector(0,0,150)+d*60,Spine[0]+FVector(0,0,55)+d*170,Spine[0]+d*FVector(290,290,0)+FVector(0,0,5),Spine[0]+d*400-FVector(0,0,45)};TArray<float> Rr={55,44,30,14};FStyle S2;S2.Sides=14;Tube(B,Cr,Rr,S2,k*5.f,[](int,int32& s,float& f){s=0;f=0;});}}
	// the stubs that hold the nest
	for(int i=0;i+1<Stubs.Num();i+=2){TArray<FVector> C;TArray<float> Rd;for(int k=0;k<=8;k++){const float t=k/8.f;C.Add(FMath::Lerp(Stubs[i],Stubs[i+1],t)+FVector(0,0,FMath::Sin(t*3.14f)*40));Rd.Add(FMath::Lerp(50.f,16.f,t));}FStyle S;S.Sides=16;Tube(B,C,Rd,S,i*9.f,[](int,int32& s,float& f){s=0;f=0;});}
	if(Stubs.Num()>=2)NestAt=Stubs[1];
	Skin->bUseComplexAsSimpleCollision=true;Section(Skin,0,B,true,Mat(TEXT("/Game/Lanes/tree/MI_tree_bark.MI_tree_bark")));
	Skin->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);Skin->SetCollisionObjectType(ECC_WorldStatic);Skin->SetCollisionResponseToAllChannels(ECR_Block);
	// the crown: twigs and leaves above and behind, open over the nest
	Isms={Ism(this,RootComponent,TEXT("SM_LemonLeafA")),Ism(this,RootComponent,TEXT("SM_LemonLeafB")),Ism(this,RootComponent,TEXT("SM_LemonBlossom"))};
	FBark Tw;const FVector TopP=Spine.Last();TArray<FVector> Spots,Dirs;
	for(int k=0;k<16;k++)
	{
		const float a=k*2.399f,r=(float)Rs.FRandRange(550.f,1250.f);FVector e=Crown+FVector(FMath::Cos(a)*r,FMath::Sin(a)*r,(float)Rs.FRandRange(-250.f,800.f));if(FVector::Dist2D(e,NestAt)<520&&e.Z>NestAt.Z-200)e+=(e-NestAt).GetSafeNormal2D()*560;
		const FVector o=TopP-FVector(0,0,(float)Rs.FRandRange(0.f,500.f));TArray<FVector> C;TArray<float> Rd;for(int i=0;i<=10;i++){const float t=i/10.f;C.Add(FMath::Lerp(o,e,t)+FVector((float)Rs.FRandRange(-30.f,30.f),(float)Rs.FRandRange(-30.f,30.f),FMath::Sin(t*3.14f)*220));Rd.Add(FMath::Lerp(30.f,4.f,t));}
		FStyle S;S.Sides=9;S.Ridge=.07f;S.Moss=.3f;Tube(Tw,C,Rd,S,k*4.f,[](int,int32& s,float& f){s=0;f=0;});for(int i=4;i<=10;i++){Spots.Add(C[i]);Dirs.Add((C[i]-C[i-1]).GetSafeNormal());}
	}
	Section(Skin,1,Tw,false,Mat(TEXT("/Game/Lanes/tree/MI_tree_bark.MI_tree_bark")));
	for(int k=0;k<Leaves;k++){const int i=Rs.RandHelper(Spots.Num());const FVector Out=(Dirs[i]+FVector((float)Rs.FRandRange(-1.f,1.f),(float)Rs.FRandRange(-1.f,1.f),0)).GetSafeNormal();Isms[k%2]->AddInstance(LeafT(Rs,Spots[i]+Out*(float)Rs.FRandRange(0.f,60.f),Out,(float)Rs.FRandRange(.8f,1.4f)),true);}
	for(int k=0;k<40;k++){const int i=Rs.RandHelper(Spots.Num());Isms[2]->AddInstance(FTransform(FRotator((float)Rs.FRandRange(-35.f,35.f),(float)Rs.FRandRange(0.f,360.f),0),Spots[i]+FVector((float)Rs.FRandRange(-40.f,40.f),(float)Rs.FRandRange(-40.f,40.f),(float)Rs.FRandRange(0.f,50.f)),FVector(1)),true);}
}
void ATreeTrunk::Tick(float Dt)
{
	Super::Tick(Dt);if(Frame>0){SumMs+=Frame;Frames++;MaxMs=FMath::Max(MaxMs,Frame);}Frame=0;
	if(ABough::Lean!=Shown){Shown=FMath::FInterpTo(Shown,ABough::Lean,Dt,2.f);const FQuat q(FVector(1,.3f,0).GetSafeNormal(),Shown);const FVector o=ABough::LeanBase;Skin->SetWorldLocationAndRotation(o-q.RotateVector(o),q);for(auto& I:Isms)I->SetWorldLocationAndRotation(o-q.RotateVector(o),q);if(FMath::Abs(Shown-ABough::Lean)<.001f)Shown=ABough::Lean;}
	AJelly* j=Jel(this);if(!j||Spine.Num()<2)return;const FVector c=j->Com();
	if(FVector::Dist2D(c,Spine[0])<5000)
	{
		ZMax=FMath::Max(ZMax,(float)c.Z);for(TActorIterator<ABough>It(GetWorld());It;++It)if(It->TouchAge<.05f)Top=FMath::Max(Top,It->Id);
		if(j->Body.Touching>0&&FVector::Dist2D(c,NestAt)<300&&c.Z>NestAt.Z-30&&c.Z<NestAt.Z+400)Top=9;
		// sit quietly in the nest and the tree lets its blossom down on you, slowly, once per visit
		const bool InNest=FVector::Dist2D(c,NestAt)<320&&c.Z>NestAt.Z-40&&c.Z<NestAt.Z+400;
		if(!InNest){Quiet=0;if(FVector::Dist(c,NestAt)>1500)Gift=0;}
		else if(j->Vel().Size()<60){Quiet+=Dt;if(Quiet>2.5f&&Gift<36){Quiet-=.12f;Gift++;if(Gift==1)UGSound(this,"leaf_brush",c+FVector(0,0,300),.35f,1.3f);if(auto* L=ALitter::Get(GetWorld()))L->Add(3+Gift%3,FTransform(FRotator(FMath::FRandRange(-50.f,50.f),FMath::FRandRange(0.f,360.f),20),c+FVector(FMath::FRandRange(-170.f,170.f),FMath::FRandRange(-170.f,170.f),FMath::FRandRange(260.f,420.f)),FVector(.5f)),FVector(0,0,-20),FMath::VRand()*2);}}
		// a petal now and then lets go and turns in the light
		Drift-=Dt;if(Drift<0&&Drifted<60){Drift=FMath::FRandRange(.7f,1.8f);Drifted++;if(auto* L=ALitter::Get(GetWorld()))L->Add(3+Drifted%3,FTransform(FRotator(FMath::FRandRange(-60.f,60.f),FMath::FRandRange(0.f,360.f),30),FVector(Spine[0].X+FMath::FRandRange(-1700.f,600.f),Spine[0].Y+FMath::FRandRange(-1700.f,500.f),FMath::FRandRange(700.f,2300.f)),FVector(.5f)),FVector(FMath::FRandRange(-60.f,20.f),FMath::FRandRange(-60.f,20.f),-30),FMath::VRand()*3);}
	}
}

// ---- vine
AVine::AVine(){PrimaryActorTick.bCanEverTick=true;RootComponent=CreateDefaultSubobject<USceneComponent>("Root");RootComponent->SetMobility(EComponentMobility::Movable);Skin=CreateDefaultSubobject<UProceduralMeshComponent>("Skin");Skin->SetupAttachment(RootComponent);Skin->SetUsingAbsoluteLocation(true);Skin->SetUsingAbsoluteRotation(true);Skin->SetCollisionEnabled(ECollisionEnabled::NoCollision);}
void AVine::BeginPlay()
{
	Super::BeginPlay();FRandomStream Rs(Bough*31+7);if(Bough>=0){Bo=ABough::Find(GetWorld(),Bough);if(Bo.IsValid())Anchor=Bo->Tip()-FVector(0,0,20);}
	const float Sp=Length/(NN-1);for(int i=0;i<NN;i++){X[i]=Xp[i]=Anchor-FVector(0,0,Sp*i);Off.Add(FVector(FMath::Sin(i*1.3f)*9,FMath::Cos(i*.9f)*9,0));}
	TArray<FVector> C;TArray<float> Rd;for(int i=0;i<NN;i++){C.Add(FVector(0,0,-Sp*i));Rd.Add(FMath::Lerp(15.f,8.f,float(i)/NN));}FStyle S;S.Sides=7;S.Ridge=.05f;S.Moss=0;Tube(Rope,C,Rd,S,3,[](int i,int32& s,float& f){s=i;f=0;});
	Section(Skin,0,Rope,false,Mat(TEXT("/Game/Lanes/tree/MI_tree_vine.MI_tree_vine")));
	Ivy=Ism(this,RootComponent,TEXT("SM_IvyLeaf"));for(int k=0;k<110;k++){const int n=1+Rs.RandHelper(NN-2);const float a=(float)Rs.FRandRange(0.f,6.283f);const FVector d(FMath::Cos(a),FMath::Sin(a),(float)Rs.FRandRange(-.5f,.3f));const FTransform T(FRotationMatrix::MakeFromXZ(d.GetSafeNormal(),FVector(d.X*.5f,d.Y*.5f,1).GetSafeNormal()).ToQuat(),d*(float)Rs.FRandRange(10.f,45.f)+FVector(0,0,(float)Rs.FRandRange(-Sp,0.f)*.6f),FVector((float)Rs.FRandRange(.5f,1.05f)*(n>NN-4?.7f:1)));Lf.Add({n,T});Ivy->AddInstance(T,true);}
	Draw();
}
void AVine::Draw()
{
	TArray<FVector> V,N;V.SetNumUninitialized(Rope.V.Num());N.SetNumUninitialized(Rope.V.Num());const float Sp=Length/(NN-1);
	for(int32 i=0;i<Rope.V.Num();i++){const FBarkVert& v=Rope.V[i];const int s=v.Seg;const FVector d=(X[FMath::Min(s+1,NN-1)]-X[FMath::Max(s-1,0)]).GetSafeNormal();const FQuat q=FQuat::FindBetweenNormals(FVector(0,0,-1),d);const FVector rel=v.P-FVector(0,0,-Sp*s);V[i]=X[s]+Off[s]+q.RotateVector(rel);N[i]=q.RotateVector(v.N);}
	Skin->UpdateMeshSection_LinearColor(0,V,N,TArray<FVector2D>(),TArray<FLinearColor>(),TArray<FProcMeshTangent>(),false);
	for(int i=0;i<Lf.Num();i++){const FLf& l=Lf[i];const FVector d=(X[l.N+1]-X[l.N-1]).GetSafeNormal();const FQuat q=FQuat::FindBetweenNormals(FVector(0,0,-1),d);FTransform T=l.Rel;T.SetLocation(X[l.N]+Off[l.N]+q.RotateVector(l.Rel.GetLocation()));T.SetRotation(q*l.Rel.GetRotation());Ivy->UpdateInstanceTransform(i,T,true,false,true);}
}
void AVine::Tick(float Dt)
{
	Super::Tick(Dt);if(!J.IsValid()){J=Jel(this);if(J.IsValid())AddTickPrerequisiteActor(J.Get());return;}const double T0=FPlatformTime::Seconds();Dt=FMath::Clamp(Dt,.001f,.033f);AJelly* j=J.Get();const FVector c=j->Com();Cool-=Dt;
	const float Sp=Length/(NN-1);if(Bo.IsValid())Anchor=Bo->Tip()-FVector(0,0,20);
	const bool Space=j->In.Jump,Press=Space&&!bSpaceWas;bSpaceWas=Space;
	if(!bHeld&&FVector::Dist2D(c,Anchor)>Length+900){return;}
	if(!bHeld&&j->In.Catch&&Cool<=0)
	{
		int Best=-1;float D=50*j->Size+80;for(int i=5;i<NN-1;i++){const float d=FMath::PointDistToSegment(c,X[i],X[i+1]);if(d<D){D=d;Best=i;}}
		if(Best>=0){bHeld=true;H=c;HV=j->Vel();Hs=FMath::Clamp((float)FVector::Dist(c,Anchor),400.f,Length);UGSound(this,"grab",c,1);UGSound(this,"leaf_brush",c,1);}
	}
	if(bHeld)
	{
		const float m=JMass(j);
		if(!j->In.Catch||Press||FVector::Dist(c,H)>320||j->In.Reset){bHeld=false;Cool=.45f;if(Press){j->Kick(FVector(0,0,330)+FVector(HV.X,HV.Y,0).GetSafeNormal()*160);}UGSound(this,"peel",c,.8f);}
		else
		{
			const FRotationMatrix Yaw(FRotator(0,j->View.X,0));FVector Wish=Yaw.GetScaledAxis(EAxis::X)*j->In.Move.X+Yaw.GetScaledAxis(EAxis::Y)*j->In.Move.Y;const FVector rad=(H-Anchor).GetSafeNormal();Wish-=rad*FVector::DotProduct(Wish,rad);
			for(int s=0;s<3;s++){const float h=Dt/3;HV.Z-=G*h;HV+=Wish*460*h;HV*=FMath::Exp(-.07f*h);H+=HV*h;const FVector d=H-Anchor;const float l=d.Size();if(l>Hs){const FVector n=d/l;H=Anchor+n*Hs;const float out=FVector::DotProduct(HV,n);if(out>0)HV-=n*out;}}
			if(j->Body.Touching>5){H=FMath::Lerp(H,c,FMath::Min(1.f,8*Dt));HV=FMath::Lerp(HV,j->Vel(),FMath::Min(1.f,8*Dt));}
			const FVector dv=HV+(H-c)*11.f-j->Vel();j->Body.ReleaseAnchors();j->Body.Impulse(Gel::V3(dv.X,dv.Y,dv.Z));
			if(Bo.IsValid())Bo->Load(Anchor,FVector(0,0,-FMath::Min(m,500.f)*G*Dt),Dt);
			SwingSnd-=Dt;if(SwingSnd<0&&HV.Size()>480){SwingSnd=1.4f;UGSound(this,"leaf_brush",H,.4f,.8f);}
		}
	}
	// the rest of the strand
	const int g=bHeld?FMath::Clamp((int)(Hs/Sp),1,NN-1):0;bool Near=bHeld||FVector::Dist2D(c,Anchor)<2500;float Moved=0;
	if(bAsleep&&!bHeld&&!(FMath::PointDistToSegment(c,X[0],X[NN-1])<50*j->Size+200))return;
	for(int i=1;i<NN;i++){const FVector v=(X[i]-Xp[i])*.992f;Xp[i]=X[i];const float t=GetWorld()->GetTimeSeconds();X[i]+=v+FVector(FMath::Sin(t*.7f+i*.21f)*14,FMath::Cos(t*.53f+i*.17f)*12,-G)*Dt*Dt;if(!bHeld){const FVector d=X[i]-c;const float l=d.Size(),R=50*j->Size+14;if(l<R&&l>1)X[i]=c+d/l*R;}}
	for(int it=0;it<24;it++){X[0]=Anchor;if(bHeld){for(int i=1;i<=g;i++)X[i]=FMath::Lerp(Anchor,H,FMath::Min(1.f,i*Sp/Hs));}for(int i=g;i<NN-1;i++){const FVector d=X[i+1]-X[i];const float l=d.Size();if(l<1e-3f)continue;const FVector e=d*(1-Sp/l);if(i==g)X[i+1]-=e;else{X[i]+=e*.5f;X[i+1]-=e*.5f;}}}
	for(int i=1;i<NN;i++)Moved=FMath::Max(Moved,(float)FVector::Dist(X[i],Xp[i]));bAsleep=!bHeld&&Moved<.6f&&!Near;
	Draw();Frame+=(FPlatformTime::Seconds()-T0)*1000;
}

// ---- lemons
void ALemon::Struck(const FVector& Pt,const FVector& V,float S,bool F)
{
	if(bSplit)return;if(F&&S>110){Split(Pt,V);return;}if(bHanging&&S>300&&Knocked)Knocked(V,S);
}
void ALemon::Fall(const FVector& V)
{
	bHanging=false;bFixed=false;Mesh->SetSimulatePhysics(true);Mesh->SetMassOverrideInKg(NAME_None,Mass,true);Mesh->SetPhysicsLinearVelocity(V);Mesh->SetAngularDamping(.5f);Mesh->WakeRigidBody();
}
void ALemon::Split(const FVector& Pt,const FVector& V)
{
	if(bSplit)return;bSplit=true;const FVector C=Mesh->Bounds.Origin;const bool Was=bHanging;if(Was&&Knocked)Knocked(V,900);
	if(bRipe)for(int k=0;k<2;k++)if(UStaticMesh* M=TreeNs::TM(TEXT("SM_LemonHalf")))
	{
		const FVector Sd=FVector::CrossProduct(V.GetSafeNormal(),FVector::UpVector).GetSafeNormal()*(k?1:-1);const FTransform T(FRotationMatrix::MakeFromZ(-Sd).ToQuat(),C+Sd*30);
		AUGProp* P=GetWorld()->SpawnActorDeferred<AUGProp>(AUGProp::StaticClass(),T);P->Mesh->SetStaticMesh(M);P->Mass=Mass*.5f;P->Stuff="wood";P->Tags.Add("Hold");P->Tags.Add("LemonJuice");P->FinishSpawning(T);P->Mesh->WakeRigidBody();P->Mesh->SetPhysicsLinearVelocity(V*.25f+Sd*180+FVector(0,0,140));
	}
	if(auto* Go=AGoo::Get(GetWorld())){Go->Dust(C,FVector::UpVector,520,22,20,FLinearColor(.93f,.82f,.18f));}if(auto* Wt=AWet::Get(GetWorld()))Wt->Add(C-FVector(0,0,40),190,.9f);
	UGSound(this,"splat_soft",C,1,1.25f);Destroy();
}

// ---- words and readings for the test bot
namespace TreeNs
{
static void Aim(UWorld* W,const FVector& To)
{
	AJelly* J=Jel(W);if(!J)return;const FVector d=To-J->Com();const float x=d.Size2D(),h=d.Z;float BestP=0,Th=80;
	for(float p=0;p<=1.001f;p+=.05f){const float v=700*FMath::Lerp(1.55f,2.45f,p)*1.0f;const float disc=v*v*v*v-G*(G*x*x+2*h*v*v);if(disc<0)continue;const float a=FMath::RadiansToDegrees(FMath::Atan((v*v+FMath::Sqrt(disc))/(G*FMath::Max(1.f,x))));if(a<=82){BestP=p;Th=a;break;}BestP=p;Th=82;}
	J->View=FVector2D(d.Rotation().Yaw,FMath::Clamp(Th-34.f,-54.f,48.f));J->AimPower=FMath::Max(.04f,BestP);
}
static FVector OnBough(const UWorld* W,int32 K,float F){if(K==9)return NestAt+FVector(0,0,110);ABough* B=ABough::Find(W,K);return B?B->At(F)+FVector(0,0,B->TopR(F)+50):FVector::ZeroVector;}
static int32 ArgI(const TArray<FString>& A,int32 i){return A.IsValidIndex(i)?FCString::Atoi(*A[i]):0;}
static float ArgF(const TArray<FString>& A,int32 i,float D=0){return A.IsValidIndex(i)?FCString::Atof(*A[i]):D;}
static FBotWord WStand(TEXT("tree_stand"),[](UWorld* W,const TArray<FString>& A){if(AJelly* J=Jel(W))J->Place(OnBough(W,ArgI(A,0),ArgF(A,1,.8f))+FVector(0,0,ArgF(A,2,0)+50*(J->Size-1)));});
static FBotWord WLeap(TEXT("tree_leap"),[](UWorld* W,const TArray<FString>& A){Aim(W,OnBough(W,ArgI(A,0),ArgF(A,1,.25f)));});
static FBotWord WFace(TEXT("tree_face"),[](UWorld* W,const TArray<FString>& A){if(AJelly* J=Jel(W)){const FVector d=FVector(ArgF(A,0),ArgF(A,1),J->Com().Z)-J->Com();J->View=FVector2D(d.Rotation().Yaw,ArgF(A,2,-10));}});
static FBotWord WMark(TEXT("tree_mark"),[](UWorld* W,const TArray<FString>&){Top=-1;ZMax=-1e9f;SumMs=MaxMs=0;Frames=0;for(TActorIterator<ABough>It(W);It;++It){It->MaxDef=0;It->SettleT=0;It->LandT=0;}});
static FBotWord WDump(TEXT("tree_dump"),[](UWorld* W,const TArray<FString>&){AJelly* J=Jel(W);if(!J)return;FString S=FString::Printf(TEXT("tree: jelly %s size %.2f top %d zmax %.0f ms %.3f max %.3f fallen %d |"),*J->Com().ToCompactString(),J->Size,Top,ZMax,Frames?SumMs/Frames:0,MaxMs,Fallen);
	for(TActorIterator<ABough>It(W);It;++It)if(It->bAwake||It->bBroken||It->MaxDef>5)S+=FString::Printf(TEXT(" B%d def=%.0f max=%.0f v=%.0f set=%.1f%s"),It->Id,It->Deflect(),It->MaxDef,It->Speed(),It->SettleT,It->bBroken?TEXT(" BROKEN"):TEXT(""));UE_LOG(LogUG,Display,TEXT("%s"),*S);});
static FBotRead RDef(TEXT("tree_def"),[](const UWorld* W){ABough* B=ABough::Find(W,0);return B?(double)B->Deflect():-999.0;});
static FBotRead RLow(TEXT("tree_low"),[](const UWorld* W){ABough* B=ABough::Find(W,0);return B&&B->Deflect()>B->Sag*.65f&&B->Vel(1).Z>-60?1.0:0.0;});
static FBotRead RMax(TEXT("tree_maxdef"),[](const UWorld* W){ABough* B=ABough::Find(W,0);return B?(double)B->MaxDef:-999.0;});
static FBotRead RSet(TEXT("tree_settle"),[](const UWorld* W){ABough* B=ABough::Find(W,0);return B?(double)B->SettleT:-999.0;});
static FBotRead RSpd(TEXT("tree_speed"),[](const UWorld* W){float s=0;for(TActorIterator<ABough>It(const_cast<UWorld*>(W));It;++It)s=FMath::Max(s,It->Speed());return (double)s;});
static FBotRead RStill(TEXT("tree_still"),[](const UWorld* W){float s=0;for(TActorIterator<ABough>It(const_cast<UWorld*>(W));It;++It)s=FMath::Max(s,It->Speed());return s<12?1.0:0.0;});
static FBotRead RBrk(TEXT("tree_broken"),[](const UWorld* W){int n=0;for(TActorIterator<ABough>It(const_cast<UWorld*>(W));It;++It)n+=It->bBroken;return (double)n;});
static FBotRead RTop(TEXT("tree_top"),[](const UWorld*){return (double)Top;});
static FBotRead RZ(TEXT("tree_zmax"),[](const UWorld*){return (double)ZMax;});
static FBotRead RMs(TEXT("tree_ms"),[](const UWorld*){return Frames?SumMs/Frames:0.0;});
static FBotRead RVine(TEXT("tree_vine"),[](const UWorld* W){for(TActorIterator<AVine>It(const_cast<UWorld*>(W));It;++It)if(It->bHeld)return 1.0;return 0.0;});
static FVector MarkP=FVector::ZeroVector;
static FBotWord WHere(TEXT("tree_here"),[](UWorld* W,const TArray<FString>&){if(AJelly* J=Jel(W))MarkP=J->Com();});
static FBotRead RMoved(TEXT("tree_moved"),[](const UWorld* W){AJelly* J=Jel(W);return J?(double)FVector::Dist(J->Com(),MarkP):0.0;});
static AVine* HeldVine(const UWorld* W){for(TActorIterator<AVine>It(const_cast<UWorld*>(W));It;++It)if(It->bHeld)return *It;return nullptr;}
static FBotRead RFwd(TEXT("tree_fwd"),[](const UWorld* W){AVine* V=HeldVine(W);return V&&V->SwingV().X>60?1.0:0.0;});
static FBotRead RBack(TEXT("tree_back"),[](const UWorld* W){AVine* V=HeldVine(W);return V&&V->SwingV().X<-60?1.0:0.0;});
static FBotRead RRel(TEXT("tree_rel"),[](const UWorld* W){AVine* V=HeldVine(W);return V&&V->SwingV().X>330&&V->SwingP().X>V->Anchor.X+60&&V->SwingV().Z>40?1.0:0.0;});
static FBotRead RTer(TEXT("tree_terrace"),[](const UWorld* W){AJelly* J=Jel(W);return J&&J->Com().X>4450&&J->Com().Z>-150&&J->Com().Z<2400&&FMath::Abs(J->Com().Y)<2200?1.0:0.0;});
static FBotRead RFall(TEXT("tree_fallen"),[](const UWorld*){return (double)Fallen;});
static FBotRead ROk(TEXT("tree_finite"),[](const UWorld* W){for(TActorIterator<ABough>It(const_cast<UWorld*>(W));It;++It)if(It->Tip().ContainsNaN()||!FMath::IsFinite(It->Energy()))return 0.0;return 1.0;});
}
