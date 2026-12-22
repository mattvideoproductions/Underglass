#include "Friends.h"
#include "Story.h"
#include "Goo.h"
#include "Wet.h"
#include "Sound_.h"
#include "Critter.h"
#include "Bot.h"
#include "Underglass.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SphereComponent.h"
#include "Components/BoxComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Engine/OverlapResult.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Kismet/GameplayStatics.h"

static float Rnd(float a,float b){return FMath::FRandRange(a,b);}
// the bot's camera that stays with an animal (for looking and filming only)
static int32 CamWho=0; static float CamAz=0,CamEl=20,CamD=300,CamFov=32; static FVector CamAt=FVector::ZeroVector;
static void Follow(AJelly*j,const FVector&T,float Dt){CamAt=CamAt.IsZero()?T:FMath::Lerp(CamAt,T,1-FMath::Exp(-7*Dt));const FVector P=CamAt+FRotator(CamEl,CamAz,0).Vector()*CamD;j->bFree=true;j->FreeP=P;j->FreeR=(CamAt-P).Rotation();j->FreeFov=CamFov;j->FreeFocus=(CamAt-P).Size();}
static int32 Trace=0;
#define TRACE(...) if(Trace){UE_LOG(LogUG,Display,__VA_ARGS__);}
static bool Sane(const FVector&V){return !V.ContainsNaN()&&V.GetAbsMax()<2e4;}
static float Ease(float Dt,float Lag){return 1-FMath::Exp(-Dt/Lag);}
static UStaticMesh* Sm(const TCHAR*N){return LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Lanes/friends/%s.%s"),N,N));}
static UStaticMesh* Shared(const TCHAR*N){return LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Mesh/%s.%s"),N,N));}
static FQuat XZ(const FVector&X,const FVector&Z){return FRotationMatrix::MakeFromXZ(X,Z).ToQuat();}
static AJelly* Pawn(const UObject*C){return Cast<AJelly>(UGameplayStatics::GetPlayerPawn(C,0));}
static void Dust(const UWorld*W,const FVector&P,const FVector&N,float Pow,int32 Count,float Size){if(auto*G=AGoo::Get(W))G->Dust(P,N,Pow,Count,Size);}

// ================================================================ the knock
void FUGTumble::Start(const FVector&At,const FQuat&Rot,const FVector&Vel){P=At;Q=Rot;V=Vel;const FVector A=FVector::CrossProduct(FVector::UpVector,Vel).GetSafeNormal();W=A*FMath::Min(16.f,(float)Vel.Size()*.016f)+FVector(Rnd(-3,3),Rnd(-3,3),Rnd(-4,4));On=true;Ground=false;T=0;Down=0;}
void FUGTumble::Step(const UWorld*Wd,const AActor*Me,const AActor*Skip,float Dt,float Radius,float Upright,float Power)
{
	T+=Dt;V.Z-=980*Dt;if(!Sane(V)){V=FVector::ZeroVector;}V=V.GetClampedToMaxSize(2000);Ground=false;FCollisionQueryParams Cq(SCENE_QUERY_STAT(Tumble),false,Me);if(Skip)Cq.AddIgnoredActor(Skip);FVector Mv=V*Dt;
	for(int k=0;k<3&&Mv.SizeSquared()>1e-4f;k++){FHitResult H;if(!Wd->SweepSingleByChannel(H,P,P+Mv,FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(Radius),Cq)){P+=Mv;break;}if(H.bStartPenetrating){P+=H.Normal*(H.PenetrationDepth+.5f);continue;}const FVector Nn=H.ImpactNormal;P=H.Location+Nn*.3f;const float Vn=FVector::DotProduct(V,Nn);if(Vn<0)V-=Nn*Vn*(Vn<-160?1.34f:1.f);const FVector Vt=V-Nn*FVector::DotProduct(V,Nn);if(Vt.Size()>90)W=FMath::Lerp(W,FVector::CrossProduct(Nn,Vt)/Radius,Ease(Dt,.09f));V-=Vt*Ease(Dt,.22f);if(Nn.Z>.5f)Ground=true;Mv*=1-H.Time;Mv-=Nn*FVector::DotProduct(Mv,Nn);}
	// resting contact: the last sweep may not report it
	if(!Ground){FHitResult H;Ground=Wd->SweepSingleByChannel(H,P,P-FVector(0,0,2.5f),FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(Radius),Cq)&&H.ImpactNormal.Z>.5f;}
	if(Ground)
	{
		// a domed back: it lands on it and rocks; righting is the same spring pointed the other way
		const FVector U=Q.GetUpVector(),Goal(0,0,Upright>0?1:-1);FVector A=FVector::CrossProduct(U,Goal);const float Ang=FMath::Atan2((float)A.Size(),(float)FVector::DotProduct(U,Goal));if(A.Size()<.02f)A=Q.GetForwardVector();
		W+=A.GetSafeNormal()*Ang*(Upright>0?34*Power:20)*Dt;W*=FMath::Exp(-(Upright>0?5.f:1.7f)*Dt);Down+=Dt;
	}
	else W*=FMath::Exp(-.3f*Dt);
	const float Wl=W.Size();if(Wl>.01f)Q=FQuat(W/Wl,FMath::Min(Wl,26.f)*Dt)*Q;Q.Normalize();if(P.Z<-4200)V=FVector::ZeroVector;
}

// ================================================================ Bramblewick
enum{Thorax,Abdomen,Head,ScapeL,ScapeR,FlagL,FlagR,Tongue1,Tongue2,PollenL,PollenR,WingFL,WingFR,WingHL,WingHR,BlurL,BlurR,Drop,Leg0};
static const FVector Hip[3]={{15,8,-9},{7,11,-11},{-1,10,-9}};
static const FVector Rest[3]={{33,23,-36},{7,36,-36},{-30,30,-36}};
static const float Seg[3][3]={{16,15,11},{18,18,12},{22,23,15}};

AFriendBee::AFriendBee()
{
	PrimaryActorTick.bCanEverTick=true;RootComponent=CreateDefaultSubobject<USceneComponent>("Root");RootComponent->SetMobility(EComponentMobility::Movable);
	Ball=CreateDefaultSubobject<USphereComponent>("Ball");Ball->SetupAttachment(RootComponent);Ball->SetUsingAbsoluteLocation(true);Ball->InitSphereRadius(27);Ball->SetCollisionEnabled(ECollisionEnabled::QueryOnly);Ball->SetCollisionObjectType(ECC_WorldDynamic);Ball->SetCollisionResponseToAllChannels(ECR_Ignore);Ball->SetCollisionResponseToChannel(ECC_GameTraceChannel1,ECR_Block);Ball->SetGenerateOverlapEvents(false);
}
UStaticMeshComponent* AFriendBee::Mk(const TCHAR*N,bool bShadow)
{
	auto*C=NewObject<UStaticMeshComponent>(this);C->SetStaticMesh(Sm(N));C->SetMobility(EComponentMobility::Movable);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetGenerateOverlapEvents(false);C->SetCastShadow(bShadow);C->SetupAttachment(RootComponent);C->SetUsingAbsoluteLocation(true);C->SetUsingAbsoluteRotation(true);C->SetUsingAbsoluteScale(true);C->RegisterComponent();
	for(int i=0;i<C->GetNumMaterials();i++)if(auto*M=C->CreateDynamicMaterialInstance(i))Mids.Add(M);Part.Add(C);return C;
}
void AFriendBee::BeginPlay()
{
	Super::BeginPlay();const TCHAR*N[]={TEXT("SM_FB_Thorax"),TEXT("SM_FB_Abdomen"),TEXT("SM_FB_Head"),TEXT("SM_FB_Scape"),TEXT("SM_FB_Scape"),TEXT("SM_FB_Flagellum"),TEXT("SM_FB_Flagellum"),TEXT("SM_FB_Tongue"),TEXT("SM_FB_Tongue"),TEXT("SM_FB_Pollen"),TEXT("SM_FB_Pollen"),TEXT("SM_FB_WingF"),TEXT("SM_FB_WingF"),TEXT("SM_FB_WingH"),TEXT("SM_FB_WingH"),TEXT("SM_FB_Blur"),TEXT("SM_FB_Blur"),TEXT("SM_FB_Drop")};
	for(int i=0;i<Leg0;i++)Mk(N[i],i<WingFL);for(int i=0;i<6;i++){Mk(TEXT("SM_FB_Femur"));Mk(i>=4?TEXT("SM_FB_TibiaH"):TEXT("SM_FB_Tibia"));Mk(TEXT("SM_FB_Tarsus"));}
	Setup(GetActorLocation(),false);
}
void AFriendBee::EndPlay(const EEndPlayReason::Type R){Super::EndPlay(R);}
float AFriendBee::Floor(const FVector&At,float Down)const{FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(BeeFloor),false,this);if(J.IsValid())Q.AddIgnoredActor(J.Get());if(GetWorld()->SweepSingleByChannel(H,At+FVector(0,0,40),At-FVector(0,0,Down),FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(6),Q))return H.ImpactPoint.Z;return -1e6f;}
void AFriendBee::Setup(const FVector&At,bool bReady)
{
	bFriend=bReady;S=bReady?Free:Spent;T=0;Vel=FVector::ZeroVector;Tum.On=false;const float Z=Floor(At);GroundZ=Z>-1e5f?Z:At.Z;Pos=FVector(At.X,At.Y,bReady?FMath::Max((float)At.Z,GroundZ+38):GroundZ+25);bGround=Pos.Z<GroundZ+50;bFlying=!bGround;Yaw=GetActorRotation().Yaw;Roll=bReady?0:78;Pitch=0;DropK=-1;Tongue=0;GrabCool=0;Cool=1;Sore=0;Job=0;JobT=0;Still=0;
	for(int i=0;i<6;i++){const int p=i/2,s=i%2?1:-1;Leg[i]=FLeg();Leg[i].Foot=Leg[i].To=Pos+FRotator(0,Yaw,0).RotateVector(FVector(Rest[p].X,Rest[p].Y*s,-24));}
}
void AFriendBee::Note(const TCHAR*Id,const TCHAR*X){if(auto*St=AStory::Get(GetWorld()))St->Note(Id,X);}
void AFriendBee::Go(ES N){if(N==S)return;UE_LOG(LogUG,Display,TEXT("bee %d>%d after %.1fs at %s"),(int)S,(int)N,T,*Pos.ToCompactString());S=N;T=0;}
void AFriendBee::React(EUGTouch K,const FVector&V)
{
	auto*j=J.Get();if(!j)return;Last=K;Still=0;
	if(K==EUGTouch::Nudge){Look=2.2f;Cool=.6f;const FVector D=(Pos-j->Com()).GetSafeNormal2D();Vel+=D*40;UGSound(this,"bee_buzz",Pos,.35f,1.2f);return;}
	if(S==Carry)Release();
	if(K==EUGTouch::Ram)
	{
		FVector Out=V*.62f*FMath::Sqrt(j->Size);if(FVector::DotProduct(Out.GetSafeNormal2D(),(Pos-j->Com()).GetSafeNormal2D())<.2f)Out=(Pos-j->Com()).GetSafeNormal2D()*Out.Size();Out=Out.GetClampedToMaxSize(880);Out.Z=FMath::Max(190.f,(float)Out.Size2D()*.42f);
		Tum.Start(FVector(Pos.X,Pos.Y,FMath::Max((float)Pos.Z,GroundZ+28))+FVector(0,0,4),Rot,Out);Tumbles++;Cool=1.f;Sore+=30;bGround=false;bFlying=false;Go(Tumbled);UGSound(this,"thud_wood",Pos,.5f,1.6f);UGSound(this,"bee_buzz",Pos,.8f,1.5f);Dust(GetWorld(),Pos,FVector::UpVector,260,10,16);
		for(auto&L:Leg)L.V=Out*.6f+FVector(Rnd(-90,90),Rnd(-90,90),Rnd(0,120));if(bFriend)Note(TEXT("bee_ram"),TEXT("Bramblewick! Watch where you're flying!"));return;
	}
	if(K==EUGTouch::Land){Cool=1.2f;Sore+=12;Go(Squash);Dust(GetWorld(),FVector(Pos.X,Pos.Y,GroundZ+3),FVector::UpVector,200,14,14);UGSound(this,"thud_wood",Pos,.6f,1.8f);return;}
	if(K==EUGTouch::Goo){Cool=1.5f;if(S!=Spent){Go(Gooed);}return;}
	if(K==EUGTouch::Frost){Cool=1.5f;Ice=1;if(S!=Spent)Go(Frozen);return;}
}
void AFriendBee::Struck(const FVector&P,const FVector&V,float Speed,bool bFrost)
{
	auto*j=J.Get();if(!j||S==Carry||S==Ride||S==Tumbled||Cool>0)return;
	if(bFrost){React(EUGTouch::Frost,V);return;}
	if(V.Z<-300&&j->Com().Z>Pos.Z+25*j->Size)React(EUGTouch::Land,V);else if(Speed*FMath::Sqrt(j->Size)>400&&V.Size2D()>300)React(EUGTouch::Ram,V);
}
void AFriendBee::Sense(float Dt)
{
	auto*j=J.Get();const FVector C=j->Com(),Vj=j->Vel();const float R=50*j->Size;const FVector Rel=C-Pos;const float D=Rel.Size();
	const bool Touch=D<R+33;const float Appr=FVector::DotProduct(JV-Vel,-Rel.GetSafeNormal());
	if(S!=Carry&&S!=Ride&&S!=Tumbled&&Cool<=0&&Touch)
	{
		if(j->Essence==EEssence::Frost)React(EUGTouch::Frost,JV);
		else if(JV.Z<-260&&Rel.Z>R*.55f)React(EUGTouch::Land,JV);
		else if(Appr*FMath::Sqrt(j->Size)>390&&JV.Size2D()>300)React(EUGTouch::Ram,JV);
		else if(j->Melt>.5f&&S!=Gooed)React(EUGTouch::Goo,JV);
		else if(Appr>12&&S!=Spent&&j->AirTime<.1f)React(EUGTouch::Nudge,JV);
		else if(Appr>12&&S==Spent){Look=2.2f;Cool=.6f;Last=EUGTouch::Nudge;}
	}
	// things thrown at her count too
	if((ClipT-=Dt)<=0&&S!=Carry&&S!=Tumbled&&D<2000){TArray<FOverlapResult> Ov;GetWorld()->OverlapMultiByChannel(Ov,Pos,FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(42));for(auto&o:Ov){auto*Pc=o.GetComponent();if(Pc&&Pc->IsSimulatingPhysics()&&Pc->GetPhysicsLinearVelocity().Size()>380){React(EUGTouch::Ram,Pc->GetPhysicsLinearVelocity()*.6f);break;}}ClipT=.08f;}
	JV=Vj;
}
void AFriendBee::Move(const FVector&Delta,bool bCargo)
{
	auto*j=J.Get();FCollisionQueryParams Q(SCENE_QUERY_STAT(BeeMove),false,this);if(j)Q.AddIgnoredActor(j);if(!Sane(Delta)){Vel=FVector::ZeroVector;return;}FVector D=Delta.GetClampedToMaxSize(120);const float R=j?50*j->Size:50;const FVector Off(0,0,-(R+52));
	for(int k=0;k<4&&D.SizeSquared()>1e-4f;k++)
	{
		FHitResult A,B;bool Ha=GetWorld()->SweepSingleByChannel(A,Pos,Pos+D,FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(27),Q);
		bool Hb=bCargo&&GetWorld()->SweepSingleByChannel(B,Pos+Off,Pos+Off+D,FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(R*.95f),Q);
		if(!Ha&&!Hb){Pos+=D;break;}const FHitResult&H=Hb&&(!Ha||B.Time<A.Time)?B:A;
		if(H.bStartPenetrating){Pos+=H.Normal*FMath::Min(H.PenetrationDepth+1,14.f);continue;}
		const float Tm=FMath::Max(0.f,H.Time-.02f);Pos+=D*Tm;D*=1-Tm;const FVector Nn=H.ImpactNormal;D-=Nn*FMath::Min(0.f,(float)FVector::DotProduct(D,Nn));Vel-=Nn*FMath::Min(0.f,(float)FVector::DotProduct(Vel,Nn));if(FMath::Abs(Nn.Z)<.6f)Vel.Z+=420*GetWorld()->GetDeltaSeconds()*4;
	}
}
void AFriendBee::Fly(float Dt,const FVector&To,float Speed,float Lag)
{
	bFlying=true;bGround=false;const FVector Wob(FMath::Sin(Clock*2.9f)*26,FMath::Cos(Clock*3.7f)*26,FMath::Sin(Clock*5.3f)*34);
	FVector Want=((To-Pos)*2.4f).GetClampedToMaxSize(Speed);
	// look ahead and climb over what is in the way
	if(FVector::Dist2D(To,Pos)>140){FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(BeeEye),false,this);if(J.IsValid())Q.AddIgnoredActor(J.Get());const FVector Fw=(To-Pos).GetSafeNormal2D();if(GetWorld()->SweepSingleByChannel(H,Pos,Pos+Fw*190,FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(30),Q))Want.Z=FMath::Max(Want.Z,360.0);}
	Vel=FMath::Lerp(Vel,Want,Ease(Dt,Lag));Move((Vel+Wob)*Dt,false);
	if(Vel.Size2D()>40)Yaw=FMath::RInterpTo(FRotator(0,Yaw,0),FRotator(0,Vel.Rotation().Yaw,0),Dt,5).Yaw;
	Pitch=FMath::FInterpTo(Pitch,FMath::Clamp((float)Vel.Z*.04f+14-(float)Vel.Size2D()*.02f,-18.f,26.f),Dt,5);Roll=FMath::FInterpTo(Roll,FMath::Sin(Clock*2.1f)*5,Dt,4);
}
void AFriendBee::Grab()
{
	auto*j=J.Get();if(j->Size>1.5f)return;if(j->Size>1.2f){Go(Strain);Ball->SetCollisionEnabled(ECollisionEnabled::NoCollision);return;}
	Go(Carry);CarryFrom=j->Com();Hold=Pos;Rise=Along=0;SlamT=0;Carries++;bJump=true;Ball->SetCollisionEnabled(ECollisionEnabled::NoCollision);UGSound(this,"bee_buzz",Pos,1,.8f);UGSound(this,"grab",Pos,.6f);Note(TEXT("bee_carry"),TEXT("I'm FLYING! Bramblewick, you're the best!"));
}
void AFriendBee::Release()
{
	if(Rise>=500&&Along>=1200)Good++;UE_LOG(LogUG,Display,TEXT("bee carry ended after %.1fs rise=%.0f along=%.0f clip=%d size=%.2f"),T,Rise,Along,Clip,J.IsValid()?J->Size:0);GrabCool=2.2f;Cool=1.2f;Job=0;JobT=0;Vel.Z=FMath::Max(Vel.Z,160.0);Go(Free);
}
void AFriendBee::Carrying(float Dt)
{
	auto*j=J.Get();const float R=50*j->Size;const FVector C=j->Com();
	const FVector Dir=FRotator(0,j->View.X,0).RotateVector(FVector(j->In.Move.X,j->In.Move.Y,0));const float Sp=420*(1.2f-.25f*j->Size);
	const float Ceil=CarryFrom.Z+R+52+920-230*j->Size;FVector Want=Dir*Sp;Want.Z=FMath::Clamp((Ceil-(float)Pos.Z)*1.3f,-110.f,290.f);if(T>10)Want.Z=-230;Want.Z+=62*FMath::Sin(T*7.2f)*j->Size;
	Vel=FMath::Lerp(Vel,Want,Ease(Dt,.5f));
	if(T<.4f){const FVector Over=C+FVector(0,0,R+52);const FVector D=(Over-Pos)*Ease(Dt,.09f);Move(D,false);}else Move(Vel*Dt,true);
	if(Dir.Size()>.1f)Yaw=FMath::RInterpTo(FRotator(0,Yaw,0),FRotator(0,Dir.Rotation().Yaw,0),Dt,3).Yaw;
	Pitch=FMath::FInterpTo(Pitch,24+(float)Vel.Z*.015f,Dt,5);Roll=FMath::Sin(T*3.6f)*7*j->Size;bFlying=true;bGround=false;
	// the jelly hangs from her legs on a soft spring: it sags, swings and lags behind
	const FVector Hang=Pos+FVector(0,0,-(R+52)-9*j->Size*j->Size);const float K=FMath::Min(1.f,T/.3f);if((Hang-C).Size()>R+450){Release();return;} // sent home or swept off: the spring must not fling it after her
	j->Kick(((Hang-C)*48-(j->Vel()-Vel)*7.5f+FVector(0,0,980))*K*Dt);
	SlamT=(Hang-C).Size()>R+150&&T>.5f?SlamT+Dt:0;
	Rise=FMath::Max(Rise,(float)(C.Z-CarryFrom.Z));Along=FMath::Max(Along,(float)FVector::Dist2D(C,CarryFrom));
	if((Lift+=Dt)>.1f){Lift=0;FCollisionQueryParams Q(SCENE_QUERY_STAT(BeeClip),false,this);Q.AddIgnoredActor(j);const bool a=GetWorld()->OverlapBlockingTestByChannel(C,FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(R*.45f),Q),b=GetWorld()->OverlapBlockingTestByChannel(Pos,FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(17),Q);if(a||b){Clip++;UE_LOG(LogUG,Display,TEXT("bee clip %s at %s"),a?TEXT("jelly"):TEXT("bee"),*C.ToCompactString());}}
	const bool Press=j->In.Jump&&!bJump;bJump=j->In.Jump;
	if((T>.5f&&Press)||j->In.Puddle||T>12||SlamT>.45f||j->Size>1.25f){Release();return;}
	if(FMath::Fmod(T,.45f)<Dt)UGSound(this,"bee_buzz",Pos,.7f,.75f+.1f*FMath::Sin(T*7));
}
void AFriendBee::Routine(float Dt)
{
	auto*j=J.Get();const FVector C=j->Com();const float R=50*j->Size;const float D=FVector::Dist(C,Pos);
	if(j->Size>1.5f&&D<1500){const FVector Top=C+FVector(0,0,R+30);Fly(Dt,Top+FVector(0,0,FVector::Dist2D(C,Pos)*.3f),900,.14f);Ball->SetCollisionEnabled(ECollisionEnabled::NoCollision);if(FVector::Dist(Pos,Top)<R*.45f+30){Go(Ride);Note(TEXT("bee_ride"),TEXT("I'm too heavy to carry now, so she's sitting on me instead. Fair enough."));}return;}
	// a friend follows you from place to place
	if(D>2600){const FVector Back=-FRotator(0,j->View.X,0).Vector();Pos=C+Back*750+FVector(0,0,520);Vel=FVector::ZeroVector;Job=4;JobT=0;}
	Still=j->Vel().Size()<50?Still+Dt:0;const bool Reach=D<420&&(j->In.Catch||j->AirTime>.12f);
	const bool Come=(Still>2.5f&&D<900&&D>0&&Job!=3)||Job==4;FVector Spot=Spots.IsValidIndex(Job)?Spots[Job]:C;
	if(Spots.IsValidIndex(Job)&&FVector::Dist(Spot,C)>3200){Job=4;JobT=0;}
	if(Reach){Fly(Dt,FVector(C.X,C.Y,C.Z+R+50),D<R+170?130:380,.2f);if(Vel.Size2D()<40)Yaw=FMath::RInterpTo(FRotator(0,Yaw,0),FRotator(0,(C-Pos).Rotation().Yaw,0),Dt,4).Yaw;return;}
	if(Come)
	{
		if(Job==4)JobT+=Dt;const FVector Side=FRotator(0,j->View.X+105,0).Vector();const float Keep=Sore>0?430.f:125+R;
		if(Still>9&&D<700){const FVector At=C+Side*(R+52);const float Z=Floor(At,400);if(Z>-1e5f){const FVector G(At.X,At.Y,Z+38);if(FVector::Dist(Pos,G)>26){Fly(Dt,G,260,.3f);LandT=0;}else{bGround=true;bFlying=false;GroundZ=Z;Vel=FVector::ZeroVector;Nod=1;Yaw=FMath::RInterpTo(FRotator(0,Yaw,0),FRotator(0,(C-Pos).Rotation().Yaw+80,0),Dt,2).Yaw;Pitch=FMath::FInterpTo(Pitch,0,Dt,4);Roll=FMath::FInterpTo(Roll,16,Dt,2);}return;}}
		FVector G=C+Side*Keep+FVector(0,0,R+70+18*FMath::Sin(Clock*1.7f));Fly(Dt,G,FMath::Min(520.f,150+D*.5f),.45f);if(Vel.Size2D()<70)Yaw=FMath::RInterpTo(FRotator(0,Yaw,0),FRotator(0,(C-Pos).Rotation().Yaw,0),Dt,3).Yaw;
		if(JobT>30){Job=0;JobT=0;}return;
	}
	// her own day: flower, water, sun, a nap in a real flower, and back to see about you
	const float Z=Floor(Spot,500);const FVector G(Spot.X,Spot.Y,(Z>-1e5f?Z:Spot.Z)+37);
	if(!bGround&&FVector::Dist(Pos,G)>30){const float Far=FVector::Dist2D(Pos,G);Fly(Dt,G+FVector(0,0,FMath::Min(260.f,Far*.45f)),430,.35f);LandT=0;JobT+=Dt*.3f;if(JobT>20){bGround=true;Pos=FMath::Lerp(Pos,G,.2f);}return;}
	if(!bGround){bGround=true;bFlying=false;LandT=0;GroundZ=G.Z-37;Vel=FVector::ZeroVector;JobT=0;Jobs++;Dust(GetWorld(),FVector(Pos.X,Pos.Y,GroundZ+3),FVector::UpVector,130,8,13);UGSound(this,"thud_wood",Pos,.3f,2);UE_LOG(LogUG,Display,TEXT("bee job %d at %s"),Job,*Pos.ToCompactString());}
	bFlying=false;GroundZ=Floor(Pos,400);Pos.Z=FMath::FInterpTo(Pos.Z,GroundZ+(Job==3?30:36),Dt,9);JobT+=Dt;
	Pitch=FMath::FInterpTo(Pitch,Job==0||Job==1?-13:Job==3?-4:0,Dt,3);Roll=FMath::FInterpTo(Roll,Job==3?22:0,Dt,2);
	if(Job==0){Pollen=FMath::Min(1.15f,Pollen+Dt*.022f);Yaw+=FMath::Sin(Clock*.6f)*28*Dt;const FVector F=FRotator(0,Yaw,0).Vector();if(FMath::Fmod(JobT,7.f)>4.5f){const FVector Nx=Pos+F*26*Dt;if(FVector::Dist2D(Nx,Spot)<130){Pos.X=Nx.X;Pos.Y=Nx.Y;}}}
	if(Job==1&&FMath::Fmod(JobT,6.f)<4){DropP=Pos+FRotator(0,Yaw,0).RotateVector(FVector(36,0,-28));}
	if(Job==3&&FMath::Fmod(Clock,4.6f)<Dt)UGSound(this,"bee_buzz",Pos,.15f,.5f);
	if(JobT>(Job==3?48:34)){Job=(Job+1)%5;JobT=0;bGround=false;Vel=FVector(0,0,260);Pos.Z+=6;}
}
void AFriendBee::Think(float Dt)
{
	auto*j=J.Get();const FVector C=j->Com();const float R=50*j->Size;const float D=FVector::Dist(C,Pos);const FRotator Yr(0,Yaw,0);
	const bool Down=S==Spent||S==Drink||S==Groom||S==Warm||S==Squash||S==Gooed||S==Frozen||S==Rear;
	if(Down){GroundZ=Floor(Pos,500);if(GroundZ<-1e5f)GroundZ=Pos.Z-30;const float Zt=GroundZ+(S==Spent?25:S==Squash?20:34);if(Pos.Z>Zt+30){Vel.Z-=980*Dt;Pos.Z=FMath::Max(Zt,(float)(Pos.Z+Vel.Z*Dt));}else{Pos.Z=FMath::FInterpTo(Pos.Z,Zt,Dt,8);Vel=FVector::ZeroVector;}bGround=true;bFlying=false;}
	if(j->Size>=1.95f&&!bFriend&&(S==Spent||S==Free)&&D<R+260){Go(Rear);}
	switch(S)
	{
	case Spent:
	{
		Roll=FMath::FInterpTo(Roll,78,Dt,4);Pitch=FMath::FInterpTo(Pitch,3*FMath::Sin(Clock*1.1f),Dt,4);if(D<700)Note(TEXT("bee_spent"),TEXT("That's Bramblewick. She's worn herself out again, and she looks really thirsty."));
		const bool Near=D<R+112;
		if(Near&&j->Essence==EEssence::Honey){DropK=0;DropFrom=C+(Pos-C).GetSafeNormal()*R;Go(Drink);}
		else if(Near&&j->In.Clench){Clench+=Dt;if(Clench>.35f){Clench=0;j->SizeGoal=FMath::Max(.6f,j->SizeGoal-.035f);DropK=0;DropFrom=C+(Pos-C).GetSafeNormal()*R*.9f;Go(Drink);UGSound(this,"dew",C,.8f,.8f);if(auto*G=AGoo::Get(GetWorld()))G->Burst(DropFrom,(Pos-C).GetSafeNormal(),260,7,3,7,FVector::ZeroVector);}}
		else Clench=0;
		if(FMath::Fmod(Clock,5.2f)<Dt){Buzz=.55f;UGSound(this,"bee_buzz",Pos,.3f,.6f);Dust(GetWorld(),FVector(Pos.X,Pos.Y,GroundZ+4),FVector::UpVector,110,5,11);}
		break;
	}
	case Drink:
		Roll=FMath::FInterpTo(Roll,0,Dt,T<.7f?3.f:6.f);Pitch=FMath::FInterpTo(Pitch,-9,Dt,4);if(FVector::Dist2D(C,Pos)>30)Yaw=FMath::RInterpTo(Yr,FRotator(0,(C-Pos).Rotation().Yaw,0),Dt,3).Yaw;
		if(T>3.3f){Tongue=0;DropK=-1;Go(Groom);}break;
	case Groom:
		Pitch=FMath::FInterpTo(Pitch,8,Dt,4);Roll=FMath::FInterpTo(Roll,0,Dt,6);if(T>2.6f)Go(Warm);break;
	case Warm:
		Pitch=FMath::FInterpTo(Pitch,6,Dt,4);Buzz=FMath::Min(1.f,T/1.2f);if(FMath::Fmod(T,.3f)<Dt){UGSound(this,"bee_buzz",Pos,.2f+T*.25f,.55f+T*.18f);Dust(GetWorld(),FVector(Pos.X,Pos.Y,GroundZ+4),FVector::UpVector,90+T*60,4,12);}
		if(T>2.4f){const bool First=!bFriend;bFriend=true;Go(Free);bGround=false;Vel=FVector(0,0,300);Pos.Z+=8;Job=4;JobT=0;Still=0;if(First)Note(TEXT("bee_friend"),TEXT("She liked that! I think we're friends now."));}break;
	case Free:
		Routine(Dt);
		if(S==Free&&GrabCool<=0&&Sore<22&&j->Size<=1.5f){const bool E=j->In.Catch&&FVector::Dist(C,Pos-FVector(0,0,45))<R+105,Leap=(j->Vel().Z>260||j->AirTime>.3f)&&D<R+72;if(E||Leap)Grab();}
		break;
	case Carry:Carrying(Dt);break;
	case Strain:
	{
		const FVector Over=C+FVector(0,0,R+52);Fly(Dt,T<1.5f?Over+FVector(0,0,12*FMath::Sin(T*14)):C+FVector(R+200,0,R+200),420,.12f);if(T<1.5f){j->Kick(FVector(0,0,620*Dt));Pitch=34;Buzz=1;if(FMath::Fmod(T,.3f)<Dt)UGSound(this,"bee_buzz",Pos,1,1.25f);}
		Note(TEXT("bee_heavy"),TEXT("She won't lift me while I'm carrying something this heavy."));if(T>2.6f){GrabCool=3;Go(Free);}break;
	}
	case Ride:
	{
		const float Fast=FMath::Clamp((float)j->Vel().Size()/600,0.f,1.f);const FVector Top=C+FVector(0,0,R+27-4*Fast);Pos=FMath::Lerp(Pos,Top,Ease(Dt,.035f));Vel=j->Vel();bGround=false;bFlying=false;
		WarnT-=Dt;if(WarnT<=0){WarnT=.2f;bool Was=bWarn;bWarn=false;const FVector Fw=FRotator(0,j->View.X,0).Vector();auto Foe=[&](const FVector&P){const FVector d=P-C;if(d.Size()<1700+R&&FVector::DotProduct(d.GetSafeNormal2D(),Fw)<-.1f){bWarn=true;DropFrom=P;}};
			for(TActorIterator<ABeetle>It(GetWorld());It;++It)if(It->State()>0&&It->State()<7)Foe(It->GetActorLocation());for(TActorIterator<AActor>It(GetWorld());It;++It)if(It->ActorHasTag("Enemy"))Foe(It->GetActorLocation());if(bWarn&&!Was){Note(TEXT("bee_warn"),TEXT("Bramblewick's buzzing at something. Is it behind me? It's behind me, isn't it."));}}
		const float Face=bWarn?(DropFrom-C).Rotation().Yaw:j->View.X;Yaw=FMath::RInterpTo(Yr,FRotator(0,Face,0),Dt,bWarn?8:2.5f).Yaw;Pitch=FMath::FInterpTo(Pitch,bWarn?28:-4+16*Fast,Dt,7);Roll=FMath::FInterpTo(Roll,bWarn?9*FMath::Sin(Clock*31):4*FMath::Sin(Clock*.8f),Dt,9);
		if(bWarn){Buzz=1;if(FMath::Fmod(Clock,.3f)<Dt)UGSound(this,"bee_buzz",Pos,1,1.6f);}
		if(j->Size<=1.5f){bGround=false;Vel=FVector(0,0,320);Job=4;JobT=0;GrabCool=1.5f;Go(Free);}break;
	}
	case Tumbled:
	{
		const bool Right=Tum.T>3.1f;const float Power=FMath::Clamp((Tum.T-3.1f)/1.4f,.25f,1.6f);
		// she rights herself on her wings: short angry bursts, each stronger than the last
		if(Right&&FMath::Fmod(Tum.T,.75f)<.22f){Buzz=1;Tum.W+=Tum.Q.GetForwardVector()*(9+Tum.T)*Dt*3;if(Tum.Ground&&FMath::Fmod(Tum.T,.75f)<Dt){Tum.V.Z=150+Power*60;UGSound(this,"bee_buzz",Pos,.8f,1.1f);Dust(GetWorld(),Pos-FVector(0,0,24),FVector::UpVector,160,6,12);}}
		Tum.Step(GetWorld(),this,j,Dt,26,Right?1:0,Power);Pos=Tum.P;Vel=Tum.V;GroundZ=Floor(Pos,500);
		if((Tum.T>3.4f&&Tum.Ground&&Tum.Up()>.9f)||Tum.T>7.5f){Tum.On=false;const FRotator Rr=Tum.Q.Rotator();Yaw=Rr.Yaw;Pitch=Tum.Up()>.5f?Rr.Pitch:0;Roll=Tum.Up()>.5f?Rr.Roll:0;Vel=FVector::ZeroVector;LandT=0;bGround=true;Go(bFriend?Free:Spent);if(bFriend){bGround=false;Vel.Z=220;Job=4;JobT=0;GrabCool=1.5f;}}
		break;
	}
	case Squash:Pitch=FMath::FInterpTo(Pitch,0,Dt,12);Roll=FMath::FInterpTo(Roll,0,Dt,12);if(T>.9f){Yaw=FMath::RInterpTo(Yr,FRotator(0,(C-Pos).Rotation().Yaw,0),Dt,7).Yaw;Pitch=FMath::FInterpTo(Pitch,18,Dt,6);if(T<1.5f){Buzz=1;Roll=12*FMath::Sin(T*40);}}if(T>2.4f){Go(bFriend?Free:Spent);if(bFriend){bGround=true;Job=4;}}break;
	case Gooed:{const bool Honey=j->Essence==EEssence::Honey;Pitch=FMath::FInterpTo(Pitch,Honey?-16:-8,Dt,4);Roll=FMath::FInterpTo(Roll,Honey?0:13*FMath::Sin(T*9)*(T>1.6f),Dt,8);Wet=Honey?Wet:1;if(Honey){DropP=Pos+Yr.RotateVector(FVector(34,0,-32));}if(T>3.6f)Go(bFriend?Free:Spent);break;}
	case Frozen:Pitch=FMath::FInterpTo(Pitch,-6,Dt,5);Roll=2.6f*FMath::Sin(Clock*47)*FMath::Min(1.f,(4-T)*.5f);if(T>4)Go(bFriend?Free:Spent);break;
	case Rear:
	{
		Pitch=FMath::FInterpTo(Pitch,34,Dt,7);Roll=FMath::FInterpTo(Roll,0,Dt,7);Yaw=FMath::RInterpTo(Yr,FRotator(0,(C-Pos).Rotation().Yaw,0),Dt,6).Yaw;Buzz=D<R+170?.8f:.2f;
		if(D<R+90){const FVector Nx=Pos-(C-Pos).GetSafeNormal2D()*90*Dt;if(Floor(Nx,120)>-1e5f){Pos.X=Nx.X;Pos.Y=Nx.Y;}}
		if(D>R+330||j->Size<1.9f)Go(Spent);break;
	}
	default:break;
	}
}
void AFriendBee::SetPartsT(int32 I,const FVector&P,const FQuat&Q,const FVector&Sc){Part[I]->SetWorldTransform(FTransform(Q,P,Sc));}
void AFriendBee::Pose(float Dt)
{
	auto*j=J.Get();const FVector C=j->Com();const float R=50*j->Size;LandT+=Dt;
	const bool Fl=bFlying||(S==Strain);
	// landing: a bounce, a lurch, and a quick look round to see whether anybody saw
	float Bounce=0,Lurch=0;if(bGround&&LandT<.9f){Bounce=FMath::Abs(FMath::Sin(LandT*9))*14*FMath::Exp(-LandT*4);Lurch=FMath::Sin(LandT*11)*20*FMath::Exp(-LandT*3.5f);}
	float Droop=0,Dip=0;if(S==Free&&Fl){const float p=FMath::Fmod(Clock,9.7f);if(p<1.3f){Droop=FMath::Min(1.f,p)*(p<1.05f?1:0);Dip=-34*FMath::Sin(FMath::Min(p,1.05f)/1.05f*1.5708f)*(p<1.05f?1:FMath::Max(0.f,1.3f-p)*4);}}
	if(S==Free&&bGround&&Job==3)Droop=.8f+.2f*FMath::Sin(Clock*.9f);if(Nod>0&&S==Free&&bGround&&Job!=3)Droop=.6f;Nod=0;
	const float Shiver=(S==Warm||S==Frozen||Buzz>.4f)?FMath::Sin(Clock*71)*.7f:0;
	Rot=Tum.On?Tum.Q:FRotator(Pitch+Lurch*.4f,Yaw,Roll+Lurch).Quaternion();
	const FVector B=Pos+FVector(0,0,Bounce+Dip+Shiver);const float Sq=S==Squash?FMath::Max(.55f,1-FMath::Max(0.f,1-T/.9f)*.5f-(T<.9f?.0f:0)):1;const FVector Fat(1+(1-Sq)*.35f,1+(1-Sq)*.5f,Sq);
	auto W=[&](const FVector&L){return B+Rot.RotateVector(L*Fat);};
	SetPartsT(Thorax,B,Rot,Fat);
	const float Breath=S==Spent?.05f*FMath::Sin(Clock*2.2f):S==Warm?.09f*FMath::Sin(Clock*17):.035f*FMath::Sin(Clock*(Fl?9:3.1f));
	const float Sting=S==Rear?-12:S==Carry?14+5*FMath::Sin(T*7):Fl?8:0;
	SetPartsT(Abdomen,W(FVector(-7,0,0)),Rot*FRotator(Sting+Breath*30,0,0).Quaternion(),Fat*FVector(1+Breath,1+Breath*.5f,1+Breath));
	// head and where she looks
	FVector LookAt=C;float Hy=0,Hp=-Droop*30;bool Watch=Look>0||S==Squash||S==Rear||(S==Free&&FVector::Dist(C,Pos)<500);Look=FMath::Max(0.f,Look-Dt);
	if(bGround&&LandT>.7f&&LandT<2.4f){Hy=LandT<1.3f?55:LandT<1.9f?-55:0;Watch=false;}
	if(Watch&&!Tum.On){const FVector L=Rot.UnrotateVector(LookAt-B);Hy=FMath::Clamp((float)FMath::RadiansToDegrees(FMath::Atan2(L.Y,L.X)),-48.f,48.f);Hp+=FMath::Clamp((float)FMath::RadiansToDegrees(FMath::Atan2(L.Z,L.Size2D())),-25.f,30.f);}
	if(S==Groom)Hp+=-14+6*FMath::Sin(T*7);
	const FQuat Hq=Rot*FRotator(Hp,Hy,0).Quaternion();const FVector Hb=W(FVector(21.5f,0,0));auto H=[&](const FVector&L){return Hb+Hq.RotateVector(L);};
	SetPartsT(Head,Hb,Hq,Fat);
	for(int s=0;s<2;s++)
	{
		const float m=s?1:-1;const float Alert=Look>0?1:0,Wig=FMath::Sin(Clock*(S==Spent?1.3f:6.1f)+s*2.3f);
		FVector A(.55f+Alert*.4f,m*(.55f-Alert*.25f),.62f-Droop*.8f+Wig*.12f);FVector Fd(.9f,m*(.42f-Alert*.3f),-.15f-Droop*.6f+Wig*.2f);
		if(Look>0){const FVector To=Hq.UnrotateVector(C-H(FVector(12,m*3,4))).GetSafeNormal();Fd=FMath::Lerp(Fd,To,.7f);if(Look>1.2f)Fd.Z+=.35f*FMath::Sin(Clock*22+s*3.1f);}
		if(Fl&&S!=Carry){A.X*=.8f;Fd.Z-=.2f;}if(S==Frozen){A=FVector(.1f,m*.3f,.4f);Fd=FVector(-.4f,m*.5f,-.6f);}
		if(S==Groom){const float g=.5f+.5f*FMath::Sin(T*5+s*3.14f);Fd=FVector(.8f,m*.1f,-.8f*g);}
		const FVector Base=H(FVector(11.6f,m*2.9f,4.2f)),Ad=Hq.RotateVector(A.GetSafeNormal());SetPartsT(ScapeL+s,Base,XZ(Ad,Rot.GetUpVector()));const FVector El=Base+Ad*10;SetPartsT(FlagL+s,El,XZ(Hq.RotateVector(Fd.GetSafeNormal()),Rot.GetUpVector()));
	}
	// tongue: folded under the chin, out to what she drinks
	const bool Suck=S==Drink||(S==Gooed&&j->Essence==EEssence::Honey)||(S==Free&&bGround&&(Job==0||(Job==1&&FMath::Fmod(JobT,6.f)<4)));
	Tongue=FMath::FInterpTo(Tongue,Suck?1.f:0.f,Dt,Suck?3.5f:9.f);
	const FVector Mouth=H(FVector(8.5f,0,-9));FVector Tip=S==Free&&Job==0?H(FVector(13+2*FMath::Sin(Clock*5),0,-30)):DropP;
	if(S==Drink){const float In=FMath::Clamp(T/.55f,0.f,1.f);const FVector Sit=Mouth+Rot.RotateVector(FVector(17,0,-9));DropP=FMath::Lerp(DropFrom,Sit,In)+FVector(0,0,FMath::Sin(In*3.14159f)*30);Tip=DropP;}
	const float Dr=S==Drink?FMath::Lerp(1.f,.12f,FMath::Clamp((T-.8f)/2.3f,0.f,1.f)):0;Part[Drop]->SetVisibility(Dr>.01f||(S==Free&&bGround&&Job==1));
	const float Dw=S==Free?.9f:Dr;SetPartsT(Drop,S==Free?Pos+Rot.RotateVector(FVector(38,0,-31)):DropP,FQuat::Identity,FVector(1.25f*Dw*(1+.05f*FMath::Sin(Clock*11)),1.25f*Dw*(1-.04f*FMath::Sin(Clock*11)),1.05f*Dw));
	{const FVector To=FMath::Lerp(Mouth+Rot.RotateVector(FVector(-9,0,-7)),Tip,Tongue);const FVector El=FMath::Lerp((Mouth+To)*.5f,FMath::Lerp(Mouth,To,.5f)+Rot.RotateVector(FVector(7,0,0)),Tongue);
	const FVector A=El-Mouth,Bv=To-El;const float La=FMath::Min((float)A.Size(),17.f),Lb=FMath::Min((float)Bv.Size(),19.f);SetPartsT(Tongue1,Mouth,XZ(A.GetSafeNormal(),Rot.GetUpVector()),FVector(La/10,1,1));SetPartsT(Tongue2,Mouth+A.GetSafeNormal()*La,XZ(Bv.GetSafeNormal(),Rot.GetUpVector()),FVector(Lb/10,.8f,.8f));}
	// wings: folded over the back, shivering to warm up, a blur when she flies
	const bool Beat=Fl||S==Carry||(S==Ride&&bWarn)||(S==Tumbled&&Buzz>.5f)||(S==Squash&&Buzz>.5f);Flap+=Dt*(S==Carry?151:173);
	const float Bz=Buzz;Buzz=FMath::Max(0.f,Buzz-Dt*1.6f);
	for(int w=0;w<2;w++)for(int s=0;s<2;s++)
	{
		const float m=s?1:-1;const FVector Root=W(FVector(w?4:10,m*9.5f,w?11.2f:12.8f));FQuat Q;
		if(Beat){const float a=1.02f*FMath::Sin(Flap+w*.6f)+.18f;Q=Rot*FQuat(FVector::ForwardVector,m*a)*FRotator(0,m*(w?30:10),0).Quaternion();}
		else{const float Sp=S==Frozen?1.f:S==Spent?0:S==Rear?1:0;const float v=Bz*.34f*FMath::Sin(Clock*97+w);Q=Rot*FRotator(0,m*((w?77.f:83.f)-(S==Rear?30:0)-Sp*(S==Frozen?-5:0)),0).Quaternion()*FQuat(FVector::ForwardVector,m*(v+(w?.02f:.07f)+(S==Rear?.5f:0)))*FQuat(FVector::RightVector,.05f);}
		SetPartsT((w?WingHL:WingFL)+s,Root,Q,FVector(1,s?-1:1,1));
	}
	for(int s=0;s<2;s++){const float m=s?1:-1;Part[BlurL+s]->SetVisibility(Beat);SetPartsT(BlurL+s,W(FVector(9,m*10,12)),Rot*FRotator(0,m*14,0).Quaternion(),FVector(1,s?-1:1,1));}
	for(int i=WingFL;i<=WingHR;i++)if(auto*M=Cast<UMaterialInstanceDynamic>(Part[i]->GetMaterial(0)))M->SetScalarParameterValue("Fade",Beat?.5f:1.f);
	// legs: planted feet that step in arcs, loose ones that swing
	const FRotator Yr(0,Tum.On?0:Yaw,0);
	for(int i=0;i<6;i++)
	{
		const int p=i/2,s=i%2?1:-1;FLeg&L=Leg[i];const FVector Hp0=W(FVector(Hip[p].X,Hip[p].Y*s,Hip[p].Z));
		const float L1=Seg[p][0],L2=Seg[p][1],L3=Seg[p][2];FVector Want;bool Plant=false,Loose=false,Snap=false;
		if(Tum.On){const bool Kick=Tum.Ground&&Tum.Up()<.3f;Want=W(FVector(Rest[p].X*.8f,Rest[p].Y*s*.85f,-30))+(Kick?Rot.RotateVector(FVector(14*FMath::Sin(Clock*13+i*2.1f),0,12*FMath::Cos(Clock*11+i*1.7f))):FVector::ZeroVector);Loose=true;}
		else if(S==Carry||S==Strain){const float Grip=FMath::Clamp(S==Carry?T/.25f:1.f,0.f,1.f);const FVector On=C+Yr.RotateVector(FVector((1-p)*R*.62f,s*R*(p==1?.66f:.46f),R*(p==1?.66f:.74f)));Want=FMath::Lerp(W(FVector(Rest[p].X*.6f,Rest[p].Y*s*.6f,-46)),On,Grip);Snap=true;}
		else if(S==Ride){const FVector Dir=Yr.RotateVector(FVector((1-p)*.55f,s*(p==1?.72f:.52f),.62f+(bWarn&&p==0?.3f:0))).GetSafeNormal();Want=C+Dir*(R*.99f);Snap=true;}
		else if(Fl){Want=W(FVector(Rest[p].X*.55f-(p==2?6:0),Rest[p].Y*s*.55f,-41+(p==0?8:0)+3*FMath::Sin(Clock*4+i)));Loose=true;}
		else
		{
			const float Sp=S==Squash?1.35f:S==Spent?1:1;Want=Pos+Yr.RotateVector(FVector(Rest[p].X*Sp,Rest[p].Y*s*Sp*(S==Frozen?.55f:1),0));Want.Z=GroundZ+1.5f;Plant=true;
			if(S==Spent){Plant=false;Snap=true;Want=W(FVector(Rest[p].X*.75f,Rest[p].Y*s*.7f,-25));if(s<0)Want.Z=FMath::Max((float)Want.Z,GroundZ+2);else Want.Z=FMath::Max((float)Want.Z-6,GroundZ+2);
				if(i==1){const float tw=FMath::Fmod(Clock,2.3f);if(tw<.9f)Want+=FVector(0,0,18*FMath::Abs(FMath::Sin(tw*17))*(1-tw))+Rot.RotateVector(FVector(9*FMath::Sin(tw*23),0,0));}}
			if(S==Groom&&p==0){Plant=false;const float g=.5f+.5f*FMath::Sin(T*5+(s>0?3.14f:0));Want=H(FVector(14+4*g,s*(5+4*g),7-18*g));Snap=true;}
			if(S==Gooed&&(p==0?T<1.8f:p==2&&T>=1.8f)){Plant=false;Snap=true;const float g=.5f+.5f*FMath::Sin(T*11+(s>0?3.14f:0));Want=p==0?H(FVector(13,s*(3+6*g),1-12*g)):W(FVector(-22-14*g,s*13,13-6*g));}
			if(S==Rear&&p==0){Plant=false;Snap=true;Want=W(FVector(38,s*24,12+5*FMath::Sin(Clock*9+i)));}
			if(S==Drink&&p==0){Want=Pos+Yr.RotateVector(FVector(36,s*16,0));Want.Z=GroundZ+1.5f;}
		}
		if(Loose){const FVector A=(Want-L.Foot)*(Tum.On?110:190)-(L.V-Vel)*(Tum.On?8:17)+FVector(0,0,Tum.On?-500:-90);L.V+=A*Dt;L.Foot+=L.V*Dt;const FVector d=L.Foot-Hp0;const float Max=L1+L2+L3;if(d.Size()>Max){L.Foot=Hp0+d.GetSafeNormal()*Max;L.V=FMath::Lerp(L.V,Vel,.5);}if(Tum.On&&L.Foot.Z<GroundZ+2){L.Foot.Z=GroundZ+2;L.V.Z=0;}L.K=1;L.To=L.Foot;}
		else if(Snap){L.Foot=FMath::Lerp(L.Foot,Want,Ease(Dt,.04f));L.V=Vel;L.K=1;L.To=L.Foot;}
		else if(Plant){if(L.K>=1){const bool Other=Leg[i^1].K>=1&&Leg[(i+2)%6].K>=1;if(FVector::Dist(L.Foot,Want)>(Other?11:30)){L.From=L.Foot;L.To=Want;L.K=0;}}if(L.K<1){L.K=FMath::Min(1.f,L.K+Dt/.13f);L.Foot=FMath::Lerp(L.From,L.To,L.K)+FVector(0,0,FMath::Sin(L.K*3.14159f)*10);}L.V=FVector::ZeroVector;}
		// two bones to the ankle, then the tarsus down to the claw
		const FVector Out=(Rot.RotateVector(FVector((1-p)*.45f,s,0))).GetSafeNormal();const FVector Ankle=L.Foot-(Out*.82f+(Tum.On?Rot.GetUpVector()*-.4f:FVector(0,0,-.55f))).GetSafeNormal()*L3*.9f;
		FVector d=Ankle-Hp0;const float Len=FMath::Clamp((float)d.Size(),FMath::Abs(L1-L2)+1,L1+L2-.3f);d=d.GetSafeNormal();const FVector End=Hp0+d*Len;
		FVector Pole=Out+Rot.GetUpVector()*1.5f;Pole=(Pole-d*FVector::DotProduct(Pole,d)).GetSafeNormal();const float a=(L1*L1-L2*L2+Len*Len)/(2*Len),h=FMath::Sqrt(FMath::Max(0.f,L1*L1-a*a));const FVector Knee=Hp0+d*a+Pole*h;
		SetPartsT(Leg0+i*3,Hp0,XZ(Knee-Hp0,Pole),FVector(L1/10,1,1));SetPartsT(Leg0+i*3+1,Knee,XZ(End-Knee,Pole),FVector(L2/10,1,1));const FVector Toe=L.Foot-End;SetPartsT(Leg0+i*3+2,End,XZ(Toe,Rot.GetUpVector()),FVector(FMath::Clamp((float)Toe.Size(),L3*.6f,L3*1.25f)/11.8f,1,1));
		if(p==2){const FVector Td=(End-Knee).GetSafeNormal();SetPartsT(PollenL+(s>0),Knee+(End-Knee)*.55f+Out*3.2f,XZ(Td,Pole),FVector(1.25f,1,1.15f)*Pollen);}
	}
	// wet and frost show on the coat
	float Wn=0;if(auto*Wt=AWet::Get(GetWorld()))Wn=Wt->At(Pos-FVector(0,0,26));const float Ow=Wet,Oi=Ice;Wet=Wn>.25f?1.f:FMath::Max(0.f,Wet-Dt*.09f);Ice=S==Frozen?Ice:FMath::Max(0.f,Ice-Dt*.25f);
	for(auto&M:Mids){M->SetScalarParameterValue("Wet",Wet);M->SetScalarParameterValue("Frost",Ice);}
}
void AFriendBee::Tick(float Dt)
{
	Super::Tick(Dt);Dt=FMath::Min(Dt,.033f);if(!J.IsValid()){J=Pawn(this);if(!J.IsValid())return;JV=J->Vel();}auto*j=J.Get();
	const float D=FVector::Dist(j->Com(),Pos);if(D>5200&&(S==Spent||(S==Free&&!bFriend)))return;
	const double T0=FPlatformTime::Seconds();T+=Dt;Clock+=Dt;Cool-=Dt;GrabCool-=Dt;Sore=FMath::Max(0.f,Sore-Dt);
	if(!Sane(Pos)||!Sane(Vel)){UE_LOG(LogUG,Warning,TEXT("bee lost her place; reset"));Setup(j->Com()+FVector(0,0,200),bFriend);}
	Sense(Dt);TRACE(TEXT("trace bee sense"));Think(Dt);TRACE(TEXT("trace bee think %d %s"),(int)S,*Pos.ToCompactString());Pose(Dt);TRACE(TEXT("trace bee pose"));if(CamWho==1)Follow(j,Pos,Dt);
	const bool Solid=S!=Carry&&S!=Ride&&S!=Strain&&j->Size<1.9f&&!(S==Free&&bFlying);Ball->SetWorldLocation(Pos);Ball->SetCollisionEnabled(Solid?ECollisionEnabled::QueryOnly:ECollisionEnabled::NoCollision);
	SetActorLocation(Pos,false,nullptr,ETeleportType::TeleportPhysics);Ms=FMath::Lerp(Ms,(float)((FPlatformTime::Seconds()-T0)*1000),.05f);
}

// ================================================================ the crew
static const float AntSize[6]={1.18f,.98f,1.45f,.74f,1.08f,1.02f};
static constexpr int32 Named=6,Crew=24,Spans=12;
static constexpr float AntLook=1.15f; // drawn a little bigger than they reckon themselves, so they read as ants and not specks
static const FVector Foot0[3]={{8.3f,12.45f,-6.3f},{-1.25f,15.4f,-6.3f},{-14.1f,15.8f,-6.3f}};
static const float HipX[3]={5.5f,1.f,-4.5f};

AFriendAnts::AFriendAnts(){PrimaryActorTick.bCanEverTick=true;RootComponent=CreateDefaultSubobject<USceneComponent>("Root");RootComponent->SetMobility(EComponentMobility::Movable);}
void AFriendAnts::Note(const TCHAR*Id,const TCHAR*X){if(auto*St=AStory::Get(GetWorld()))St->Note(Id,X);}
FVector AFriendAnts::Ground(const FVector&At,float Up,float Down)const{FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(FriendAnt),false,this);if(J.IsValid())Q.AddIgnoredActor(J.Get());if(GetWorld()->LineTraceSingleByChannel(H,At+FVector(0,0,Up),At-FVector(0,0,Down),ECC_GameTraceChannel1,Q))return H.ImpactPoint;return At;}
void AFriendAnts::BeginPlay()
{
	Super::BeginPlay();const TCHAR*N[]={TEXT("SM_AN_Body"),TEXT("SM_AN_LegF"),TEXT("SM_AN_Leg"),TEXT("SM_AN_LegR"),TEXT("SM_AN_Antenna")};
	for(int k=0;k<5;k++){auto*I=NewObject<UInstancedStaticMeshComponent>(this);I->SetStaticMesh(Shared(N[k]));I->SetMobility(EComponentMobility::Movable);I->SetCollisionEnabled(ECollisionEnabled::NoCollision);I->SetupAttachment(RootComponent);I->SetUsingAbsoluteLocation(true);I->SetUsingAbsoluteRotation(true);I->RegisterComponent();TArray<FTransform> X;X.Init(FTransform(FQuat::Identity,FVector(0,0,-9000),FVector::ZeroVector),Crew*(k?2:1));I->AddInstances(X,false,true);Isms.Add(I);}
	auto Mk=[&](UStaticMesh*S,bool bShadow){auto*C=NewObject<UStaticMeshComponent>(this);C->SetStaticMesh(S);C->SetMobility(EComponentMobility::Movable);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetCastShadow(bShadow);C->SetupAttachment(RootComponent);C->SetUsingAbsoluteLocation(true);C->SetUsingAbsoluteRotation(true);C->SetUsingAbsoluteScale(true);C->RegisterComponent();return C;};
	Mark.Add(Mk(Sm(TEXT("SM_FB_Scar")),false));Mark.Add(Mk(Sm(TEXT("SM_FB_Dust")),false));Mark.Add(Mk(Sm(TEXT("SM_FB_Drop")),false));
	Plank.Add(Mk(Shared(TEXT("SM_Splinter_A")),true));
	for(int i=0;i<Spans;i++){auto*B=NewObject<UBoxComponent>(this);B->SetMobility(EComponentMobility::Movable);B->SetupAttachment(RootComponent);B->SetUsingAbsoluteLocation(true);B->SetUsingAbsoluteRotation(true);B->SetBoxExtent(FVector(20,58,6));B->SetCollisionObjectType(ECC_WorldDynamic);B->SetCollisionResponseToAllChannels(ECR_Ignore);B->SetCollisionResponseToChannel(ECC_GameTraceChannel1,ECR_Block);B->SetCollisionEnabled(ECollisionEnabled::NoCollision);B->RegisterComponent();Boxes.Add(B);}
	Nest=Ground(Nest,150,300);Far=Ground(Far,150,300);BridgeA=Ground(BridgeA,200,300);BridgeB=Ground(BridgeB,200,300);
	for(TActorIterator<AUGProp>It(GetWorld());It;++It){if(It->ActorHasTag("AntTwig"))Twig=*It;if(It->ActorHasTag("Crumb"))Crumbs.Add(*It,It->GetActorLocation());}
	Block=Twig.IsValid()?Twig->GetActorLocation():(Nest+Far)*.5f;
	A.SetNum(Crew);for(int i=0;i<Crew;i++){FAnt&a=A[i];a.Named=i<Named?i:-1;a.Size=i<Named?AntSize[i]:Rnd(.78f,.95f);a.P=Nest+FVector(Rnd(-30,30),Rnd(-30,30),0);a.Yaw=Rnd(0,360);a.Ph=Rnd(0,9);a.S=Hide;a.Job=i%4;}
	Reset(0);
}
void AFriendAnts::Reset(int32 NewTrust)
{
	if(auto*P=Haul_.Get()){P->Mesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);P->Mesh->SetSimulatePhysics(true);}Haul_.Reset();HaulCool=1;Trust=NewTrust;Bridge=0;Sag=SagV=Strain=0;Kicks=0;for(auto&B:Boxes)B->SetCollisionEnabled(ECollisionEnabled::NoCollision);bHelped=NewTrust>0;
	for(int i=0;i<A.Num();i++){FAnt&a=A[i];a.Tum.On=false;a.Slot=-1;a.bFeet=false;a.T=0;a.S=i<Named&&bHelped?Work:Hide;if(i<2&&!bHelped){a.S=Tug;a.P=Ground(Block+FVector(i?58:-58,i?-70:70,0));a.Yaw=i?150:-30;}else a.P=Ground(Nest+FVector(Rnd(-90,90),Rnd(-60,60),0));}
}
float AFriendAnts::CrumbDist()const
{
	float Best=1e6f;for(const auto&k:Crumbs)if(auto*P=k.Key.Get()){const FVector L=P->GetActorLocation();if(FVector::Dist2D(L,k.Value)<60)continue;Best=FMath::Min(Best,(float)FVector::Dist2D(L,Nest));for(int i=0;i<Named&&i<A.Num();i++)if(A[i].S!=Hide)Best=FMath::Min(Best,(float)FVector::Dist2D(A[i].P,L));}
	return Best;
}
void AFriendAnts::Trusted(int32 D,const TCHAR*Why){const int32 Was=Trust;Trust=FMath::Clamp(Trust+D,-2,4);UE_LOG(LogUG,Display,TEXT("ants trust %d>%d (%s)"),Was,Trust,Why);}
bool AFriendAnts::Walk(FAnt&a,const FVector&To,float Speed,float Dt)
{
	FVector d=To-a.P;d.Z=0;const float L=d.Size();if(L<7*a.Size)return true;const float Want=d.Rotation().Yaw;const float Dy=FMath::FindDeltaAngleDegrees(a.Yaw,Want);a.Yaw+=FMath::Clamp(Dy,-420*Dt,420*Dt);
	const float Go=FMath::Min(L,Speed*Dt*FMath::Clamp(1-FMath::Abs(Dy)/100,0.f,1.f));const FVector F=FRotator(0,a.Yaw,0).Vector();const FVector Nx=Ground(a.P+F*Go,45,130);if(FMath::Abs(Nx.Z-a.P.Z)<40)a.P=Nx;else a.Yaw+=90*Dt;a.Gait+=(Go+FMath::Abs(Dy)*Dt*.15f)/(17*a.Size);return false;
}
void AFriendAnts::Bowl(FAnt&a,const FVector&V)
{
	auto*j=J.Get();FVector Out=(a.P-j->Com()).GetSafeNormal2D()*.45f+V.GetSafeNormal2D()*.75f;Out=Out.GetSafeNormal2D()*FMath::Clamp((float)V.Size2D()*Rnd(.55f,.95f),170.f,620.f)/FMath::Sqrt(a.Size);Out.Z=Rnd(170,330);
	a.Tum.Start(a.P+FVector(0,0,14*a.Size),a.Q,Out);a.Slot=-1;a.S=Tumbled;a.T=0;a.Cool=1.5f;Bowled++;
}
void AFriendAnts::Sense(float Dt)
{
	auto*j=J.Get();const FVector C=j->Com(),V=j->Vel();const float R=50*j->Size;KickCool-=Dt;
	for(int i=0;i<A.Num();i++)
	{
		FAnt&a=A[i];a.Cool-=Dt;if(a.S==Hide||a.S==Tumbled||a.S==Fall||a.S==Link||a.S==Climb||a.Cool>0)continue;const float Dh=FVector::Dist2D(C,a.P),Dz=C.Z-a.P.Z;
		if(Dh>R*.85f+15*a.Size||Dz>R+22||Dz<-20)continue;
		const float Sp=JV.Size2D();
		if(JV.Z<-260&&Dh<R*.8f&&Dz>R*1.15f){a.S=Flat;a.T=0;a.Cool=2;Last=EUGTouch::Land;if(KickCool<=0){KickCool=2.5f;Kicks++;Trusted(-1,TEXT("landed on"));}}
		else if(Sp*FMath::Sqrt(j->Size)>390)
		{
			Bowl(a,JV);Last=EUGTouch::Ram;UGSound(this,"thud_wood",a.P,.3f,2.2f);Dust(GetWorld(),a.P+FVector(0,0,4),FVector::UpVector,120,4,8);
			if(KickCool<=0){KickCool=2.5f;Kicks++;Trusted(-1,TEXT("bowled over"));Note(TEXT("ants_kick"),TEXT("Sorry! Sorry, everybody! I didn't see you down there!"));for(auto&b:A)if(b.S!=Hide&&b.S!=Tumbled&&b.S!=Fall&&FVector::Dist(b.P,a.P)<330){b.S=Scatter;b.T=0;b.To=b.P+(b.P-C).GetSafeNormal2D()*Rnd(150,300)+FVector(Rnd(-90,90),Rnd(-90,90),0);}}
		}
		else if(j->Essence==EEssence::Frost){if(a.S!=Frozen){a.S=Frozen;a.T=0;Last=EUGTouch::Frost;}}
		else if(j->Melt>.5f||j->Essence==EEssence::Honey){if(a.S!=Gooed){a.S=Gooed;a.T=0;Last=EUGTouch::Goo;}}
		else if(Sp>14&&a.S!=Greet&&a.S!=Haul){a.S=Greet;a.T=2.4f;a.Cool=1.4f;Last=EUGTouch::Nudge;}
	}
}
FVector AFriendAnts::Span(float s,float Side)const
{
	const FVector D=BridgeB-BridgeA;FVector P=BridgeA+D*s;const float Tri=s<LoadS?s/FMath::Max(.05f,LoadS):(1-s)/FMath::Max(.05f,1-LoadS);P.Z+=10-(12*4*s*(1-s)+Sag*FMath::Clamp(Tri,0.f,1.f));
	return P+FVector::CrossProduct(D.GetSafeNormal2D(),FVector::UpVector)*Side;
}
void AFriendAnts::BridgeTick(float Dt)
{
	auto*j=J.Get();const FVector C=j->Com();const float R=50*j->Size;const FVector D=BridgeB-BridgeA;const float Len=D.Size2D();if(Len<50)return;
	const FVector F=D.GetSafeNormal2D();const float s=FVector::DotProduct(C-BridgeA,F)/Len,Lat=FMath::Abs(FVector::DotProduct(C-BridgeA,FVector::CrossProduct(F,FVector::UpVector)));
	if(Bridge==0&&Trust>=1&&(BridgeT-=Dt)<=0&&(FVector::Dist2D(C,BridgeA)<420+R||FVector::Dist2D(C,BridgeB)<420+R)&&FMath::Abs(C.Z-BridgeA.Z)<300)
	{
		Bridge=1;BridgeT=0;int Slot=0;for(int i=0;i<A.Num();i++){FAnt&a=A[i];if(a.S==Tumbled)continue;if(a.S==Hide)a.P=Ground(BridgeA-F*Rnd(30,190)+FVector::CrossProduct(F,FVector::UpVector)*Rnd(-110,110));a.S=Link;a.Slot=Slot;a.T=-Slot*.09f;a.Ele=0;Slot++;}
		Note(TEXT("ants_bridge"),TEXT("The ants are making a bridge out of themselves! That's the coolest thing I've ever seen."));
	}
	const float Path=BridgeA.Z+10;const bool On=Bridge>=1&&Bridge<3&&s>0&&s<1&&Lat<120&&C.Z-Path>-60-Sag&&C.Z-Path<R+55;
	const float Load=On?FMath::Pow(j->Size,3.f):0;if(On)LoadS=FMath::Lerp(LoadS,FMath::Clamp(s,.08f,.92f),Ease(Dt,.08f));
	SagV+=((FMath::Min(Load,2.2f)*44-Sag)*80-SagV*7)*Dt;Sag+=SagV*Dt;if(!FMath::IsFinite(Sag)||FMath::Abs(Sag)>300){Sag=SagV=0;}
	int In=0,Want=0;for(const auto&a:A)if(a.Slot>=0){Want++;In+=a.Ele>=1;}
	if(Bridge==1&&Want>0&&In==Want){Bridge=2;UGSound(this,"ant_drum",(BridgeA+BridgeB)*.5f,.8f);}
	if(Bridge==1&&FMath::Fmod(Clock,.31f)<.017f)UGSound(this,"spider_step",(BridgeA+BridgeB)*.5f,.6f); // feet locking on to one another
	for(int i=0;i<Spans;i++)
	{
		bool Full=Bridge==1||Bridge==2;int Have=0;for(const auto&a:A)if(a.Slot>=0&&a.Slot/2==i&&a.Ele>=1)Have++;Full=Full&&Have>0;const FVector P0=Span((float)i/Spans,0),P1=Span((float)(i+1)/Spans,0);
		Boxes[i]->SetCollisionEnabled(Full?ECollisionEnabled::QueryOnly:ECollisionEnabled::NoCollision);Boxes[i]->SetWorldLocationAndRotation((P0+P1)*.5f-FVector(0,0,6),XZ(P1-P0,FVector::UpVector));Boxes[i]->SetBoxExtent(FVector((P1-P0).Size()*.5f+3,58,6),false);
	}
	// more than they can hold: they tremble, then let go
	if(Bridge>0&&Bridge<3&&Load>1.45f&&LoadS>.2f&&LoadS<.85f){Strain+=Dt;if(Strain>.16f)
	{
		Bridge=3;BridgeT=0;Strain=0;for(auto&B:Boxes)B->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		for(auto&a:A)if(a.Slot>=0){a.Tum.Start(a.P+FVector(0,0,10),a.Q,FVector(Rnd(-70,70),Rnd(-70,70),Rnd(-90,60)));a.S=Fall;a.T=0;a.Slot=-1;}UGSound(this,"leaf_brush",(BridgeA+BridgeB)*.5f,.8f,1.4f);Note(TEXT("ants_drop"),TEXT("Oh no, I broke the bridge! Everyone all right? Sorry!"));
	}}else Strain=FMath::Max(0.f,Strain-Dt);
	if(Bridge==3&&(BridgeT+=Dt)>12){Bridge=0;BridgeT=6;}
	if((Bridge==1||Bridge==2)&&FVector::Dist(C,(BridgeA+BridgeB)*.5f)>1500){Bridge=0;BridgeT=4;for(auto&B:Boxes)B->SetCollisionEnabled(ECollisionEnabled::NoCollision);for(auto&a:A)if(a.Slot>=0){a.Slot=-1;a.S=Return;a.T=0;a.To=a.P;}}
}
void AFriendAnts::One(int32 I,float Dt)
{
	FAnt&a=A[I];auto*j=J.Get();const FVector C=j->Com();const float R=50*j->Size;a.T+=Dt;const float Dj=FVector::Dist2D(C,a.P);const float Sp=86*(a.Named==2?.8f:a.Named==3?1.45f:1);
	auto Face=[&](const FVector&P,float K){a.Yaw=FMath::RInterpTo(FRotator(0,a.Yaw,0),FRotator(0,(P-a.P).Rotation().Yaw,0),Dt,K).Yaw;};
	auto Back=[&](){a.S=a.Named<0?Return:bHelped?Work:a.Named<2?Tug:Return;a.T=0;a.To=a.P;};
	if(a.Named<0&&a.S==Hide)return;
	switch(a.S)
	{
	case Hide:a.P=Nest;break;
	case Tug:
	{
		// Nib and Dot and the thing in the way: pull, sulk, try the other end, argue about whose idea it was
		const FVector Tw=Twig.IsValid()?Twig->GetActorLocation():Block,Ax=Twig.IsValid()?Twig->GetActorForwardVector().GetSafeNormal2D():FVector(0,1,0);const float m=a.Named?-1:1;const float Ph=FMath::Fmod(Clock,46.f);
		const FVector Side=FVector::CrossProduct(Ax,FVector::UpVector);
		// you are about to have a go at it: they know better than to stand in the way
		const FVector Vj=j->Vel();if(FVector::Dist2D(C,Tw)<R+340&&FVector::DotProduct(Vj,(Tw-C).GetSafeNormal2D())>-60){const FVector G=Tw+Ax*m*(R+125);if(Walk(a,G,Sp*4.5f,Dt))Face(C,9);break;}
		if(Ph<15){const FVector G=Tw+Ax*m*72+Side*m*24;if(Walk(a,G,Sp,Dt)){Face(Tw+Ax*m*72,9);const float h=FMath::Sin(Clock*5+a.Ph*.2f);a.P+=FRotator(0,a.Yaw,0).Vector()*h*14*Dt;a.Gait+=Dt*1.6f;}}
		else if(Ph<23){const FVector G=Tw+Side*m*95+Ax*m*20;if(Walk(a,G,Sp*.6f,Dt))Face(Tw,3);}
		else if(Ph<35){const FVector G=Tw-Ax*m*125+Side*m*26;if(Walk(a,G,Sp,Dt)){Face(Tw-Ax*m*100,9);a.P+=FRotator(0,a.Yaw,0).Vector()*FMath::Sin(Clock*6.3f+m)*16*Dt;a.Gait+=Dt*1.8f;}}
		else{const FVector Mid=Tw+Side*110;if(Walk(a,Mid+Ax*m*34,Sp,Dt))Face(Mid,8);}
		break;
	}
	case Work:
	{
		// four jobs each, about three quarters of a minute apiece, so no two are ever doing the same thing
		const int Job=a.Named<2?(int)(Clock/48)%4:(a.Named+(int)(Clock/41))%4;a.Job=Job;const float Ph=FMath::Fmod(Clock+a.Ph,16.f);
		const FVector Lane=Far-Nest,Across=FVector::CrossProduct(Lane.GetSafeNormal2D(),FVector::UpVector);FVector From,To;bool Pause=false;
		if(a.Named<2&&Job!=2){const float Lead=a.Named?-1:1;const float u=FMath::Fmod(Clock/13,2.f);const float k=u<1?u:2-u;const bool Corner=k<.14f||k>.86f;const FVector G=Nest+Lane*FMath::Clamp(k,.14f,.86f)+Across*60*FMath::Sin(k*7)+Lane.GetSafeNormal2D()*Lead*62*(u<1?1:-1);
			if(Corner){const float t=Clock*4+a.Named*3.14f;Walk(a,G+Across*FMath::Sin(t)*48*Lead,Sp*.8f,Dt);}else Walk(a,G,Sp*.85f,Dt);break;}
		if(Job==0){From=Nest;To=Far+Across*(a.Named-3)*24;}
		else if(Job==1){From=Nest+Across*30;To=Nest+Across*(150+a.Named*14)+Lane*.12f;}
		else if(Job==2){From=To=Nest+Lane*(.2f+.12f*a.Named)-Across*(90+12*a.Named);Pause=true;}
		else{From=To=Nest+Lane*(.42f+.06f*(a.Named%2))+Across*((a.Named/2)*46-20);Pause=true;}
		if(Pause){if(Walk(a,To,Sp,Dt)){if(Job==3)Face(Nest+Lane*(.42f+.06f*(1-a.Named%2))+Across*((a.Named/2)*46-20),6);}}
		else Walk(a,FMath::Fmod(Clock+a.Named*2.7f,14.f)<7?To:From,Sp,Dt);
		break;
	}
	case Argue:case Lost:if(a.T>4.5f){a.S=Work;a.T=0;}else a.Yaw+=FMath::Sin(a.T*2.2f+a.Named*3)*120*Dt;break;
	case Greet:if(a.T<2){const FVector G=C+(a.P-C).GetSafeNormal2D()*(R+17*a.Size);if(!Walk(a,G,Sp*1.7f,Dt))break;}Face(C,8);if(a.T>5)Back();break;
	case Scatter:Walk(a,a.To,Sp*3.1f,Dt);if(a.T>1.3f){a.S=Drum;a.T=0;}break;
	case Drum:Face(C,7);if(FMath::Fmod(a.T,.7f)<Dt)UGSound(this,"thud_wood",a.P,.12f,3);if(a.T>2.6f)Back();break;
	case Flat:if(a.T>1.6f){a.S=Drum;a.T=1.2f;}break;
	case Gooed:Walk(a,a.P+FRotator(0,a.Yaw,0).Vector()*60,14,Dt);if(a.T>4.5f)Back();break;
	case Frozen:if(a.T>4)Back();break;
	case Return:if(a.Named<0){if(Walk(a,Nest,Sp*1.8f,Dt)||a.T>9)a.S=Hide;}else if(Walk(a,Nest+Far*0+FVector(a.Named*30-70,0,0),Sp*1.5f,Dt)||a.T>6){a.S=bHelped?Work:Hide;a.T=0;}break;
	case Tumbled:case Fall:
	{
		const bool Fell=a.S==Fall;const float Wait=(Fell?4.2f:2.f)+(a.Named==2?1.2f:0)+a.Ph*.12f;const bool Right=a.Tum.T>Wait;
		if(Right&&a.Tum.Ground)a.Tum.W+=a.Tum.Q.GetForwardVector()*(I%2?1:-1)*34*Dt;
		a.Tum.Step(GetWorld(),this,j,Dt,8.5f*a.Size,Right?1:0,1.3f);a.P=a.Tum.P-FVector(0,0,8.5f*a.Size);
		if((Right&&a.Tum.Ground&&a.Tum.Up()>.85f)||a.Tum.T>Wait+2.2f){a.Tum.On=false;a.Yaw=a.Tum.Q.Rotator().Yaw;a.bFeet=false;if(Fell){a.S=Return;a.To=a.P;a.T=0;a.Ele=0;}else{a.S=Drum;a.T=1.f;}}
		break;
	}
	case Link:
	{
		if(a.T<0)break;const float s=(a.Slot/2+.5f)/Spans,Side=(a.Slot%2?1:-1)*23.f;const FVector Start=BridgeA-(BridgeB-BridgeA).GetSafeNormal2D()*26;
		if(a.Ele<=0){if(Walk(a,Start,Sp*3.2f,Dt)||a.T>1.6f)a.Ele=.001f;break;}
		a.Ele=FMath::Min(1.f,a.Ele+Dt*1.5f);const float u=FMath::InterpEaseInOut(0.f,s,a.Ele,1.6f);const FVector G=Span(u,Side*a.Ele)-FVector(0,0,13);a.P=FMath::Lerp(a.P,G,Ease(Dt,a.Ele<1?.09f:.02f));a.Yaw=(BridgeB-BridgeA).Rotation().Yaw+(a.Slot%2?8:-8)+(Strain>0?Rnd(-9,9):0);if(a.Ele<1)a.Gait+=Dt*7;if(Strain>0)a.P+=FVector(Rnd(-2,2),Rnd(-2,2),Rnd(-2,1));
		break;
	}
	case Haul:if(!Haul_.IsValid()){a.S=Drum;a.T=0;}break;
	case Gather:{const float t=a.Named*1.047f+Clock*.25f;const FVector G=C+FVector(FMath::Cos(t),FMath::Sin(t),0)*(R+30);if(Walk(a,G,Sp*2.4f,Dt))Face(C,7);if(Clock-HurtT>6&&!(j->Essence==EEssence::Glow))Back();break;}
	case Climb:
	{
		// you are a hill now
		a.Th+=Dt*(.42f+.06f*a.Named)*(a.Named%2?1:-1);a.Ele=FMath::FInterpTo(a.Ele,.35f+.95f*(.5f+.5f*FMath::Sin(a.T*.35f+a.Named*1.9f)),Dt,1.2f);const float ph=a.Th+a.Named*1.047f;const FVector Dir(FMath::Cos(ph)*FMath::Cos(a.Ele),FMath::Sin(ph)*FMath::Cos(a.Ele),FMath::Sin(a.Ele));a.P=FMath::Lerp(a.P,C+Dir*R*1.01f,Ease(Dt,a.T<1?.25f:.03f));a.Gait+=Dt*3;
		if(j->Vel().Size()>330||j->Size<2.9f||Trust<1){Bowl(a,j->Vel()+Dir*260);}break;
	}
	}
}
void AFriendAnts::Draw(float Dt)
{
	auto*j=J.Get();const FVector C=j->Com();
	for(int i=0;i<A.Num();i++)
	{
		FAnt&a=A[i];const bool Vis=a.S!=Hide;const float Sc=Vis?a.Size*AntLook:0;FVector Up=FVector::UpVector,Fw=FRotator(0,a.Yaw,0).Vector();FVector P=a.P;
		if(a.S==Climb){Up=(a.P-C).GetSafeNormal();Fw=FVector::CrossProduct(FVector::UpVector,Up).GetSafeNormal()*(a.Named%2?1:-1);}
		float Pt=0,Zo=0;
		if(a.S==Flat)Zo=-4*FMath::Max(0.f,1-a.T/1.2f);
		if(a.S==Drum)Pt=9*FMath::Abs(FMath::Sin(a.T*13));
		if(a.S==Greet&&a.T>1.4f)Pt=14;
		if(a.S==Tug&&FMath::Fmod(Clock,46.f)>=15&&FMath::Fmod(Clock,46.f)<23)Pt=-6;
		if(a.S==Work&&a.Job==2&&a.Named>=2&&FMath::Fmod(Clock+a.Ph,9.f)<4)Pt=-18;
		if(a.S!=Tumbled&&a.S!=Fall){const FQuat Q=XZ(Fw,Up)*FRotator(Pt,0,0).Quaternion();a.Q=Q;}else a.Q=a.Tum.Q;
		if(a.S==Tumbled||a.S==Fall)P=a.Tum.P-a.Q.GetUpVector()*8.5f*a.Size;
		const FTransform M(a.Q,P+Up*Zo,FVector(Sc));Isms[0]->UpdateInstanceTransform(i,Vis?M:FTransform(FQuat::Identity,a.P,FVector::ZeroVector),true,false,true);
		const bool Loose=a.S==Tumbled||a.S==Fall,Linked=a.S==Link&&a.Ele>=1;const float Sq=a.S==Flat?FMath::Max(0.f,1-a.T/1.2f):0;
		for(int l=0;l<3;l++)for(int s=0;s<2;s++)
		{
			const int k=l*2+s;const float m=s?1:-1;const FVector H(HipX[l],m*3.2f,7.6f),V0(Foot0[l].X,m*Foot0[l].Y,Foot0[l].Z);FVector Fl=H+V0;Fl.Z=0;
			if(Sq>0){Fl.Y*=1+.45f*Sq;Fl.Z=4*Sq;}
			if(a.S==Frozen)Fl=H+V0*FVector(.55f,.5f,1);
			if(Loose){const bool Kick=a.Tum.Ground&&a.Tum.Up()<.4f;const float ph=Clock*(Kick?15:7)+k*2.1f+a.Ph;Fl=H+V0*FVector(1,.82f,.4f)+FVector(5*FMath::Sin(ph),2.5f*FMath::Cos(ph*1.3f),(Kick?7:3)*FMath::Sin(ph*.8f+l));}
			if(Linked){Fl=H+FVector(l==0?15:l==1?3:-18,m*(l==1?17:11),l==1?2:5);}
			if(a.S==Gooed&&k==2+(int)(a.T*1.3f)%3)Fl=H+V0*FVector(1.25f,.7f,1.2f);
			FVector Want=M.TransformPosition(Fl);
			if(Loose||Linked||Sq>0||a.S==Climb){a.Feet[k]=Want;}
			else
			{
				const float Ph=FMath::Frac(a.Gait*.5f+((l+s)%2)*.5f);if(!a.bFeet||FVector::Dist(a.Feet[k],Want)>17*a.Size)a.Feet[k]=Want;
				else if(Ph<.5f&&a.S!=Frozen){const FVector G=Want+Fw*4.5f*a.Size*(FVector::Dist(a.Feet[k],Want)>2);a.Feet[k]=FMath::Lerp(a.Feet[k],G,Ease(Dt,.035f));}
				if(Ph<.5f&&FVector::Dist2D(a.Feet[k],Want)>2.2f*a.Size)Want=a.Feet[k]+Up*FMath::Sin(Ph*6.2832f)*3.6f*a.Size;else Want=a.Feet[k];
			}
			FVector F=M.InverseTransformPositionNoScale(Want)/FMath::Max(.01f,Sc);
			if(a.S==Tug&&l==0&&FMath::Fmod(Clock,46.f)>=16&&FMath::Fmod(Clock,46.f)<22&&s==(int)(Clock*1.3f)%2)F=FVector(21+FMath::Sin(Clock*13)*3,m*4,11);
			if(a.S==Work&&a.Job==2&&a.Named>=2&&l==0&&FMath::Fmod(Clock+a.Ph,9.f)>5)F=FVector(20+FMath::Sin(Clock*11+s*3)*4,m*4,10+FMath::Cos(Clock*11+s*3)*3);
			const FVector Vv=F-H;const float Yw=FMath::Atan2(Vv.Y,Vv.X)-FMath::Atan2(V0.Y,V0.X),El=FMath::Atan2(Vv.Z,Vv.Size2D())-FMath::Atan2(V0.Z,V0.Size2D());
			const FQuat Qy(FVector::UpVector,Yw);const FVector Ax=FVector::CrossProduct(Qy.RotateVector(FVector(V0.X,V0.Y,0)).GetSafeNormal(),FVector::UpVector);const FQuat Qe(Ax,El);
			const float Ls=FMath::Clamp((float)(Vv.Size()/V0.Size()),.7f,1.45f);const FTransform Loc(Qe*Qy,H,FVector(Ls,(s?-1:1)*Ls,Ls));
			Isms[1+l]->UpdateInstanceTransform(i*2+s,Vis?Loc*M:FTransform(FQuat::Identity,a.P,FVector::ZeroVector),true,false,true);
		}
		for(int s=0;s<2;s++)
		{
			const float m=s?1:-1;float Yw=.3f*FMath::Sin(Clock*8+a.Ph+s*2),Pit=.12f*FMath::Sin(Clock*5.3f+a.Ph*2+s);
			if(a.S==Greet){Pit=.35f*FMath::Sin(Clock*19+s*3.14f);Yw*=.4f;}
			if(a.S==Lost){Pit=-.45f;Yw=.55f*m;}
			if(a.S==Drum||(a.S==Work&&a.Named<2&&a.Job!=2)){Pit+=.3f;Yw+=.35f*FMath::Sin(Clock*14+s+a.Named*2);}
			if(a.S==Tug&&FMath::Fmod(Clock,46.f)>=35){Pit=.4f*FMath::Sin(Clock*13+a.Named*3+s);Yw=.4f*FMath::Sin(Clock*9+s*2);}
			if(a.S==Frozen){Pit=-.7f;Yw=-.4f*m;}
			const float Stub=a.Named==1&&s==1?.42f:1;const FTransform Loc(FRotator(FMath::RadiansToDegrees(Pit),FMath::RadiansToDegrees(Yw)*m,0).Quaternion(),FVector(22.2f,m*2.2f,13.5f),FVector(Stub,(s?-1:1)*Stub,Stub));
			Isms[4]->UpdateInstanceTransform(i*2+s,Vis?Loc*M:FTransform(FQuat::Identity,a.P,FVector::ZeroVector),true,false,true);
		}
		a.bFeet=true;
		if(a.Named==0){Mark[0]->SetWorldTransform(FTransform(a.Q,M.TransformPosition(FVector(14.5f,0,13.6f)),FVector(Sc*1.25f)));}
		if(a.Named==4)Mark[1]->SetWorldTransform(FTransform(a.Q,M.TransformPosition(FVector(-15.5f,0,11.2f)),FVector(Sc*.72f)));
		if(a.Named==5)Mark[2]->SetWorldTransform(FTransform(FQuat::Identity,M.TransformPosition(FVector(-14,0,15.5f)),FVector(Sc*.5f,Sc*.5f,Sc*.42f)));
		if(a.Named==0||a.Named==4||a.Named==5)Mark[a.Named==0?0:a.Named==4?1:2]->SetVisibility(Vis);
	}
	// the plank they will not put down
	const bool Held=bHelped&&A[0].S==Work&&A[1].S==Work&&A[0].Job!=2;
	const FVector E0=A[0].P+A[0].Q.RotateVector(FVector(21,0,14)*A[0].Size*AntLook),E1=A[1].P+A[1].Q.RotateVector(FVector(21,0,14)*A[1].Size*AntLook);
	if(Held&&FVector::Dist(E0,E1)<240){const FVector D=E1-E0;Plank[0]->SetWorldTransform(FTransform(XZ(D,FVector::UpVector),(E0+E1)*.5f,FVector(FMath::Clamp((float)D.Size()+26,90.f,200.f)/320,.55f,.4f)));}
	else Plank[0]->SetWorldTransform(FTransform(FRotator(0,24,0).Quaternion(),Ground(Nest+FVector(10,-80,0)),FVector(.42f,.55f,.4f)));
}
void AFriendAnts::Tick(float Dt)
{
	Super::Tick(Dt);Dt=FMath::Min(Dt,.033f);if(!J.IsValid()){J=Pawn(this);if(!J.IsValid())return;JV=J->Vel();}auto*j=J.Get();const FVector C=j->Com();const float R=50*j->Size;
	if(!bBound){bBound=true;j->OnEvent.AddWeakLambda(this,[this](const FJellyEvent&E){if(E.Kind==FJellyEvent::Hurt)HurtT=Clock;});}
	const float Dn=FMath::Min(FVector::Dist(C,Nest),FVector::Dist(C,BridgeA));if(Dn>4200){JV=j->Vel();return;}
	const double T0=FPlatformTime::Seconds();Clock+=Dt;HaulCool-=Dt;
	// the twig: it only counts if it was you who shifted it
	if(!bHelped&&Twig.IsValid())
	{
		const FVector Tw=Twig->GetActorLocation();bBlocked=FVector::Dist2D(Tw,Block)<130;if(Twig->Mesh->Bounds.GetBox().ExpandBy(R+22).IsInside(C))TwigTouched=Clock;
		if(FVector::Dist2D(Tw,Block)>130&&Clock-TwigTouched<6){bHelped=true;bBlocked=false;Trusted(FMath::Max(1,1-Trust),TEXT("twig off the path"));Note(TEXT("ants_help"),TEXT("Nib and Dot have been fighting over that twig all day. There you go, sorted!"));
			for(int i=0;i<Named;i++){FAnt&a=A[i];a.T=0;if(i<2)a.S=Lost;else{a.P=Ground(Nest+FVector(Rnd(-50,50),Rnd(-50,50),0));a.S=Greet;a.T=-i*.25f;a.bFeet=false;}}}
	}
	Sense(Dt);
	// their feet: from whichever walking ant is nearest
	{float Best=1400;FVector At=FVector::ZeroVector;for(const auto&a:A)if(a.S!=Hide){const float d=FVector::Dist(a.P,C);if(d<Best){Best=d;At=a.P;}}if(Best<1400)UGVoiceLoop(this,TEXT("ant_steps_loop"),GetUniqueID(),At,.7f,1,20);}
	// a crumb, or something small you have nudged their way
	if(!Haul_.IsValid()&&HaulCool<=0&&Trust>=0)
	{
		AUGProp*Best=nullptr;for(auto&k:Crumbs){auto*P=k.Key.Get();if(!P||P->IsHidden())continue;const FVector L=P->GetActorLocation();if(FVector::Dist2D(L,k.Value)<60||P->Mesh->GetPhysicsLinearVelocity().Size()>120)continue;for(int i=0;i<Named;i++)if(A[i].S!=Hide&&A[i].S!=Tumbled&&FVector::Dist(A[i].P,L)<430)Best=P;if(FVector::Dist2D(L,Nest)<330)Best=P;}
		if(Best){Haul_=Best;Best->Mesh->SetSimulatePhysics(false);Best->Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);HaulAt=Best->GetActorLocation();T=0;int n=0;for(int i=0;i<Named;i++){FAnt&a=A[i];if(a.S==Tumbled)continue;if(a.S==Hide){a.P=Ground(Nest);a.bFeet=false;}a.S=Haul;a.T=0;n++;}Note(TEXT("ants_crumb"),TEXT("I got them a whole crumb! They're having a party."));}
	}
	if(Haul_.IsValid())
	{
		T+=Dt;auto*P=Haul_.Get();int Near=0,Alive=0,k=0;const FVector Home=Ground(Nest+FVector(-20,0,0));
		for(int i=0;i<Named;i++){FAnt&a=A[i];if(a.S!=Haul)continue;Alive++;const float t=k++*1.047f+.5f;const FVector G=HaulAt+FVector(FMath::Cos(t)*30,FMath::Sin(t)*26,0);if(Walk(a,G,T<3.5f?190:75,Dt)||FVector::Dist2D(a.P,HaulAt)<52){Near++;a.Yaw=FMath::RInterpTo(FRotator(0,a.Yaw,0),FRotator(0,(HaulAt-a.P).Rotation().Yaw,0),Dt,8).Yaw;a.Gait+=Dt*1.5f;}}
		if(Near>=FMath::Min(3,Alive)&&Alive>0){const FVector D=Home-HaulAt;const float Go=FMath::Min((float)D.Size2D(),62*Dt);const FVector Nx=Ground(HaulAt+D.GetSafeNormal2D()*Go,60,200);HaulAt=FVector(Nx.X,Nx.Y,FMath::FInterpTo(HaulAt.Z,Nx.Z+16,Dt,6));P->SetActorLocation(HaulAt+FVector(0,0,1.5f*FMath::Sin(Clock*17)),false,nullptr,ETeleportType::TeleportPhysics);}
		if(FVector::Dist2D(HaulAt,Home)<26){P->SetActorLocation(Home,false,nullptr,ETeleportType::TeleportPhysics);P->Tags.Remove("Hold");Crumbs.Remove(P);Haul_.Reset();Carried++;Trusted(1,TEXT("crumb"));bHelped=true;HaulCool=4;for(int i=0;i<Named;i++)if(A[i].S==Haul){A[i].S=Greet;A[i].T=0;}}
		else if(Alive==0||FVector::Dist(C,P->GetActorLocation())<R+8){P->Mesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);P->Mesh->SetSimulatePhysics(true);Haul_.Reset();HaulCool=3;for(int i=0;i<Named;i++)if(A[i].S==Haul){A[i].S=Drum;A[i].T=0;}}
	}
	// come when hurt, follow a light, climb a big one
	for(int i=0;i<Named;i++)
	{
		FAnt&a=A[i];if(a.S!=Work&&a.S!=Greet)continue;const float D=FVector::Dist(a.P,C);
		if(Trust>=1&&j->Size>=2.95f&&j->Vel().Size()<90&&D<R+420){if(a.S!=Greet||a.T>.6f){a.S=Greet;a.T=FMath::Min(a.T,1.f);if(Walk(a,C+(a.P-C).GetSafeNormal2D()*R*.8f,190,0)||FVector::Dist2D(a.P,C)<R){a.S=Climb;a.T=0;a.Th=(a.P-C).Rotation().Yaw*.01745f-i*1.047f;a.Ele=.1f;}}}
		else if(Trust>=1&&(Clock-HurtT<6||(j->Essence==EEssence::Glow&&D<900))&&D<1200){a.S=Gather;a.T=0;}
		else if(j->Size>=1.95f&&Trust<1&&D<R+170&&a.S==Work){a.S=Scatter;a.T=0;a.To=a.P+(a.P-C).GetSafeNormal2D()*240;}
	}
	TRACE(TEXT("trace ants bridge %d sag %.1f"),Bridge,Sag);BridgeTick(Dt);for(int i=0;i<A.Num();i++){TRACE(TEXT("trace ant %d state %d %s"),i,(int)A[i].S,*A[i].P.ToCompactString());One(i,Dt);if(!Sane(A[i].P)){A[i].P=Nest;A[i].S=Hide;A[i].Slot=-1;A[i].Tum.On=false;}}TRACE(TEXT("trace ants draw"));Draw(Dt);TRACE(TEXT("trace ants end"));JV=j->Vel();
	if(CamWho==2){FVector M=FVector::ZeroVector;int n=0;for(int i=0;i<Named;i++)if(A[i].S!=Hide&&(!bHelped?i<2:true)){M+=A[i].P;n++;}if(n)Follow(j,M/n+FVector(0,0,10),Dt);}
	if(CamWho>=10&&CamWho-10<A.Num())Follow(j,A[CamWho-10].P+FVector(0,0,12),Dt);
	Ms=FMath::Lerp(Ms,(float)((FPlatformTime::Seconds()-T0)*1000),.05f);
}

// ================================================================ the bot's words: scene setting and readings only
template<class X> static X* First(const UWorld*W){for(TActorIterator<X>It(const_cast<UWorld*>(W));It;++It)return *It;return nullptr;}
// follow <0 off | 1 bee | 2 crew | 10+n one ant> azimuth elevation distance fov
static FBotWord WFollow(TEXT("follow"),[](UWorld*W,const TArray<FString>&a){CamWho=a.Num()?FCString::Atoi(*a[0]):0;CamAt=FVector::ZeroVector;if(a.Num()>3){CamAz=FCString::Atof(*a[1]);CamEl=FCString::Atof(*a[2]);CamD=FCString::Atof(*a[3]);}CamFov=a.Num()>4?FCString::Atof(*a[4]):32;if(!CamWho)if(auto*j=Cast<AJelly>(UGameplayStatics::GetPlayerPawn(W,0)))j->bFree=false;});
static FBotWord WTrace(TEXT("friendtrace"),[](UWorld*W,const TArray<FString>&a){Trace=a.Num()?FCString::Atoi(*a[0]):0;});
static FBotWord WBeeSetup(TEXT("beeready"),[](UWorld*W,const TArray<FString>&a){if(auto*B=First<AFriendBee>(W))if(a.Num()>2)B->Setup(FVector(FCString::Atof(*a[0]),FCString::Atof(*a[1]),FCString::Atof(*a[2])),true);});
static FBotWord WBeeSpent(TEXT("beespent"),[](UWorld*W,const TArray<FString>&a){if(auto*B=First<AFriendBee>(W))if(a.Num()>2)B->Setup(FVector(FCString::Atof(*a[0]),FCString::Atof(*a[1]),FCString::Atof(*a[2])),false);});
static FBotWord WBeeJob(TEXT("beejobset"),[](UWorld*W,const TArray<FString>&a){if(auto*B=First<AFriendBee>(W))if(a.Num())B->Job=FCString::Atoi(*a[0]);});
static FBotWord WAnts(TEXT("antsreset"),[](UWorld*W,const TArray<FString>&a){if(auto*B=First<AFriendAnts>(W))B->Reset(a.Num()?FCString::Atoi(*a[0]):0);});
#define BEE(Word,Expr) static FBotRead R##Word(TEXT(#Word),[](const UWorld*W){auto*B=First<AFriendBee>(W);return B?(double)(Expr):-1.0;});
BEE(beestate,B->State()) BEE(friend,B->bFriend) BEE(carry,B->State()==AFriendBee::Carry) BEE(ontop,B->State()==AFriendBee::Ride) BEE(carryrise,B->Rise) BEE(carrydist,B->Along) BEE(carrygood,B->Good) BEE(carries,B->Carries) BEE(beeclip,B->Clip) BEE(beetumbles,B->Tumbles) BEE(beewarn,B->bWarn) BEE(beejob,B->Job) BEE(beejobs,B->Jobs) BEE(beelast,(int)B->Last) BEE(beex,B->GetActorLocation().X) BEE(beey,B->GetActorLocation().Y) BEE(beez,B->GetActorLocation().Z) BEE(beems,B->Ms)
#define ANT(Word,Expr) static FBotRead R##Word(TEXT(#Word),[](const UWorld*W){auto*B=First<AFriendAnts>(W);return B?(double)(Expr):-1.0;});
ANT(anttrust,B->Trust) ANT(twigmoved,B->TwigMoved()) ANT(crumbnear,B->CrumbDist()) ANT(antbridge,B->Bridge) ANT(antsag,B->Sag) ANT(antbowled,B->Bowled) ANT(antblocked,B->bBlocked) ANT(anthauls,B->Carried) ANT(antlast,(int)B->Last) ANT(antms,B->Ms)
