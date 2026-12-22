#include "Foes.h"
#include "Bot.h"
#include "Story.h"
#include "Goo.h"
#include "Wet.h"
#include "Sound_.h"
#include "Underglass.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Camera/CameraComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Engine/OverlapResult.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "HAL/IConsoleManager.h"

static TAutoConsoleVariable<int32> CVarSoft(TEXT("UG.SoftSpiders"),0,TEXT("1: the jumping spider wears a round fluffy beetle body."));

namespace Foe
{
	float RR(float a,float b){return FMath::FRandRange(a,b);}
	AJelly*Jel(const UObject*O){return Cast<AJelly>(UGameplayStatics::GetPlayerPawn(O,0));}
	UStaticMesh*Ms(const TCHAR*N){return LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Lanes/foes/%s.%s"),N,N));}
	float Ease(float Now,float Goal,float Dt,float Rate){return FMath::Lerp(Now,Goal,1-FMath::Exp(-Rate*Dt));}
	const float Floor_=60.f/100; // never below the first growth stage

	// ---- the rules of fairness: one attacker at a time, breathing space after, nothing in the first minute and a half
	struct FGov{TWeakObjectPtr<AActor> Holder,Last;float Until=0,LastStart=-99,MinGap=999;bool Armed=false;const UWorld*W=nullptr;double Ms=0;int64 Frames=0;uint64 Frame=0;} Gov;
	void Fresh(const UWorld*W){if(Gov.W!=W){Gov=FGov();Gov.W=W;}}
	bool Calm(const UObject*O){auto*S=AStory::Get(O->GetWorld());auto*J=Jel(O);return (J&&J->bInputLocked)||(!Gov.Armed&&S&&S->Play<90);}
	bool May(AActor*Who){if(Calm(Who))return false;if(Gov.Holder.IsValid()&&Gov.Holder.Get()!=Who)return false;return Who->GetWorld()->GetTimeSeconds()>=Gov.Until;}
	void Begin(AActor*Who){const float Now=Who->GetWorld()->GetTimeSeconds();if(Gov.Last.IsValid()&&Gov.Last.Get()!=Who)Gov.MinGap=FMath::Min(Gov.MinGap,Now-Gov.LastStart);Gov.Holder=Who;Gov.Last=Who;Gov.LastStart=Now;}
	void End(AActor*Who,bool Harmed){if(Gov.Holder.Get()!=Who)return;Gov.Holder=nullptr;Gov.Until=Who->GetWorld()->GetTimeSeconds()+(Harmed?6.f:3.f);}
	struct FCost{double T0=FPlatformTime::Seconds();~FCost(){Gov.Ms+=(FPlatformTime::Seconds()-T0)*1000;if(Gov.Frame!=GFrameCounter){Gov.Frame=GFrameCounter;Gov.Frames++;}}};
	// takes size from the jelly, never below the first stage
	float Take(AJelly*J,float Want){const float Got=FMath::Clamp(J->SizeGoal-Floor_,0.f,Want);J->SizeGoal-=Got;return Got;}
	bool SunOn(const UWorld*W,const FVector&At){static TWeakObjectPtr<ADirectionalLight> Sun;if(!Sun.IsValid()||Sun->GetWorld()!=W)for(TActorIterator<ADirectionalLight>It(W);It;++It){Sun=*It;break;}if(!Sun.IsValid())return false;const FVector Up=-Sun->GetActorForwardVector();FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(FoeSun),false);return !W->LineTraceSingleByChannel(H,At+Up*14,At+Up*9000,ECC_Visibility,Q);}
	// something solid and still inside this ball?
	bool Solid(const UWorld*W,const FVector&At,float R,const AActor*Me){TArray<FOverlapResult> Ov;FCollisionQueryParams Q(SCENE_QUERY_STAT(FoeSolid),false,Me);if(auto*J=Jel(Me))Q.AddIgnoredActor(J);if(!W->OverlapMultiByChannel(Ov,At,FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(R),Q))return false;for(auto&O:Ov){auto*C=O.GetComponent();if(!C||C->IsSimulatingPhysics()||C->Mobility==EComponentMobility::Movable)continue;static int32 Said=0;if(Said++<14)UE_LOG(LogUG,Display,TEXT("foe inside %s %s at %s"),*GetNameSafe(C->GetOwner()),*C->GetName(),*At.ToCompactString());return true;}return false;}
}
using namespace Foe;

// ================================================================ the bead of gel
AFoeBit::AFoeBit()
{
	PrimaryActorTick.bCanEverTick=true;Ball=CreateDefaultSubobject<UStaticMeshComponent>("Ball");RootComponent=Ball;Ball->SetMobility(EComponentMobility::Movable);Ball->SetGenerateOverlapEvents(false);Ball->SetCollisionProfileName("PhysicsActor");Ball->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);Ball->SetCollisionResponseToChannel(ECC_Pawn,ECR_Ignore);
}
void AFoeBit::Fill(float In,const FVector&Throw)
{
	Amount=In;Rad=10+26*FMath::Pow(FMath::Max(In,.02f),.6f);Ball->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere")));
	if(auto*M=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Jelly/M_Essence.M_Essence"))){auto*I=UMaterialInstanceDynamic::Create(M,this);I->SetVectorParameterValue("Absorb",FLinearColor(.09f,.012f,.028f));I->SetVectorParameterValue("Tint",FLinearColor(.12f,.75f,.5f));I->SetScalarParameterValue("Self",.12f);Ball->SetMaterial(0,I);}
	SetActorScale3D(FVector(Rad/50,Rad/50,Rad*.85f/50));Ball->SetSimulatePhysics(true);Ball->SetMassOverrideInKg(NAME_None,6);Ball->SetAngularDamping(1.5f);Ball->SetLinearDamping(.3f);Ball->SetUseCCD(true);Ball->SetPhysicsLinearVelocity(Throw);
}
void AFoeBit::Tick(float Dt)
{
	Super::Tick(Dt);Age+=Dt;auto*J=Jel(this);if(!J)return;if(GetActorLocation().Z<-4100||Age>45){Age=2;SetActorLocation(J->Com()+FVector(0,0,120*J->Size+Rad),false,nullptr,ETeleportType::ResetPhysics);Ball->SetPhysicsLinearVelocity(FVector::ZeroVector);}   // it always finds its way home
	if(Age>1.1f&&FVector::Dist(J->Com(),GetActorLocation())<50*J->Size+Rad+14){J->SizeGoal+=Amount;UGSound(this,"dew_3",GetActorLocation(),.9f);if(auto*G=AGoo::Get(GetWorld()))G->Burst(GetActorLocation(),FVector::UpVector,200,10,.4f,2.f,FVector::ZeroVector);Destroy();}
}

// ================================================================ the jumping spider
namespace Spd
{
	const float K=1.f/3, U=100*K;                                   // authored metres to game units
	const FVector Pivot(0,0,.80f);                                  // turns, tumbles and squashes about here
	const float L1=.92f,L2=.86f,L3=.60f;                            // femur, tibia, tarsus
	const float Hx[4]={.36f,.16f,-.06f,-.28f},Hy[4]={.40f,.47f,.47f,.40f};
	const float Fx[4]={1.62f,.85f,-.55f,-1.48f},Fy[4]={1.05f,1.78f,1.80f,1.34f};
}
using namespace Spd;

UStaticMeshComponent*AFoeSpider::Add(const TCHAR*N_,bool bSolid)
{
	auto*C=NewObject<UStaticMeshComponent>(this);C->SetStaticMesh(Ms(N_));C->SetMobility(EComponentMobility::Movable);C->SetGenerateOverlapEvents(false);C->SetupAttachment(Root);C->SetUsingAbsoluteLocation(true);C->SetUsingAbsoluteRotation(true);C->SetUsingAbsoluteScale(true);
	C->SetCollisionEnabled(bSolid?ECollisionEnabled::QueryOnly:ECollisionEnabled::NoCollision);C->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);C->RegisterComponent();return C;
}
void AFoeSpider::BeginPlay()
{
	Super::BeginPlay();Fresh(GetWorld());SizeR=40;Size=1;
	Head=Add(TEXT("SM_JS_Head"),true);Abdomen=Add(TEXT("SM_JS_Abdomen"),true);Soft=Add(TEXT("SM_JS_Soft"),true);
	for(int s=0;s<2;s++){Palps.Add(Add(TEXT("SM_JS_Palp"),false));auto*E=Add(TEXT("SM_JS_Eye"),false);Eyes.Add(E);if(auto*M=E->GetMaterial(0)){auto*I=UMaterialInstanceDynamic::Create(M,this);E->SetMaterial(0,I);EyeMat.Add(I);}}
	for(int i=0;i<8;i++){Seg.Add(Add(TEXT("SM_JS_Femur"),false));Seg.Add(Add(TEXT("SM_JS_Tibia"),false));Seg.Add(Add(TEXT("SM_JS_Tarsus"),false));}
	auto Ism=[&](const TCHAR*Mt,int Cnt){auto*I=NewObject<UInstancedStaticMeshComponent>(this);I->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cylinder.Cylinder")));I->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,Mt));I->SetCollisionEnabled(ECollisionEnabled::NoCollision);I->SetCastShadow(false);I->SetupAttachment(Root);I->SetUsingAbsoluteLocation(true);I->SetUsingAbsoluteRotation(true);I->SetUsingAbsoluteScale(true);I->RegisterComponent();TArray<FTransform> A;A.Init(FTransform(FQuat::Identity,FVector(0,0,-90000),FVector(.0001f)),Cnt);I->AddInstances(A,false,true);return I;};
	Line=Ism(TEXT("/Game/Jelly/M_Silk.M_Silk"),10);Nest=Ism(TEXT("/Game/Jelly/M_Silk.M_Silk"),60);
	Drop=NewObject<UStaticMeshComponent>(this);Drop->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere")));Drop->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Jelly/M_Water.M_Water")));Drop->SetMobility(EComponentMobility::Movable);Drop->SetCollisionEnabled(ECollisionEnabled::NoCollision);Drop->SetupAttachment(Root);Drop->SetUsingAbsoluteLocation(true);Drop->SetUsingAbsoluteScale(true);Drop->RegisterComponent();
	Button=Add(TEXT("SM_JS_Eye"),false);Button->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Mesh/SM_Button.SM_Button")));
	Relocate(GetActorLocation(),GetActorRotation().Yaw);
	Button->SetWorldTransform(FTransform(FRotator(0,37,0),Home+FVector(-44,30,.5f),FVector(.45f)));
}
bool AFoeSpider::Ground(const FVector&A,const FVector&Up,FVector&Out)const
{
	FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(FoeGround),false,this);if(auto*Jy=J())Q.AddIgnoredActor((const AActor*)Jy);
	if(!GetWorld()->SweepSingleByChannel(H,A+Up*55,A-Up*90,FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(4),Q))return false;Out=H.ImpactPoint;return true;
}
void AFoeSpider::Relocate(const FVector&At,float InYaw)
{
	FVector G=At;FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(FoeGround),false,this);if(auto*Jy=J())Q.AddIgnoredActor((const AActor*)Jy);if(GetWorld()->SweepSingleByChannel(H,At+FVector(0,0,120),At-FVector(0,0,1500),FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(14),Q))G=FVector(At.X,At.Y,H.ImpactPoint.Z);
	Home=G;Spot=G;Goal=G;Yaw=InYaw;N=FVector::UpVector;SetActorLocationAndRotation(G,FRotator(0,InYaw,0));LastAt=G;Vl=FVector::ZeroVector;HopT=1;Crouched=0;HeadY=HeadP=HeadR=0;Cool=0;Blind=0;
	for(int i=0;i<8;i++){const int k=i/2,s=i%2?1:-1;Legs[i].Foot=Legs[i].From=Legs[i].To=G+FRotator(0,InYaw,0).RotateVector(FVector(Fx[k],s*Fy[k],0)*U);Legs[i].T=1;Legs[i].Down=true;}
	Ends(false);St=Day;StT=0;SetAct(ALook,3);
}
void AFoeSpider::SetAct(int32 A,float Secs)
{
	Act=A;ActT=0;ActLen=Secs;ActMask|=1<<A;Drop->SetVisibility(false);
	// pick a spot on the same piece of ground that is dry and near home
	Spot=Home;if(A==ASilk||A==ABask||A==ADrink){for(int k=0;k<8;k++){const float a=RR(0,6.28f)+A*2.1f;FVector G=Home+FVector(FMath::Cos(a),FMath::Sin(a),0)*RR(120,240),Out;if(Ground(G,FVector::UpVector,Out)&&FMath::Abs(Out.Z-Home.Z)<22&&WetAt(Out)<.3f){Spot=Out;break;}}}
	if(A==ADrink){Drop->SetVisibility(true);Drop->SetWorldLocation(Spot+FVector(0,0,5));Drop->SetWorldScale3D(FVector(.14f,.14f,.11f));}
	UE_LOG(LogUG,Display,TEXT("spider act %d"),A);
}
void AFoeSpider::To(EFoe Next)
{
	if(St==Next)return;UE_LOG(LogUG,Display,TEXT("spider %d>%d after %.2fs at %s"),(int)St,(int)Next,StT,*GetActorLocation().ToCompactString());
	const EFoe Was=St;St=Next;StT=0;StateMask|=1<<(int)Next;Drop->SetVisibility(false);
	if(Next==Crouch){Begin(this);CrouchSeen=0;UGSound(this,"leaf_brush",GetActorLocation(),.55f,1.9f);}
	if(Next==Day){SetAct(ALook,3);}
}
void AFoeSpider::Ends(bool bHarmed){End(this,bHarmed);Cool=bHarmed?6.f:3.f;}
float AFoeSpider::WetAt(const FVector&A)const{auto*W=AWet::Get(GetWorld());return W?W->At(A+FVector(0,0,4)):0;}
bool AFoeSpider::Watched(AJelly*Jy)const
{
	if(!Jy->Cam)return false;const FVector L=Jy->Cam->GetComponentTransform().InverseTransformPositionNoScale(Ctr);if(L.X<60)return false;
	const float Th=FMath::Tan(FMath::DegreesToRadians(Jy->Cam->FieldOfView*.5f));if(FMath::Abs(L.Y/L.X)>Th/3||FMath::Abs(L.Z/L.X)>Th*9/16/3*1.6f)return false;
	FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(FoeSeen),false,this);Q.AddIgnoredActor((const AActor*)Jy);return !GetWorld()->LineTraceSingleByChannel(H,Jy->Cam->GetComponentLocation(),Ctr+FVector(0,0,8),ECC_Visibility,Q);
}
bool AFoeSpider::Sees(AJelly*Jy)const{FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(FoeEye),false,this);Q.AddIgnoredActor((const AActor*)Jy);return !GetWorld()->LineTraceSingleByChannel(H,Ctr+FVector(0,0,14),Jy->Com(),ECC_Visibility,Q);}
void AFoeSpider::Hop(const FVector&A,float Secs){FVector G=A,Out;if(Ground(A,FVector::UpVector,Out))G=Out;else return;FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(FoeHop),false,this);if(auto*Jy=J())Q.AddIgnoredActor((const AActor*)Jy);if(GetWorld()->SweepSingleByChannel(H,Ctr+FVector(0,0,30),G+FVector(0,0,55),FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(18),Q))return;HopFrom=GetActorLocation();HopTo=G;HopT=0;}
FVector AFoeSpider::SurfaceVelocity(const FVector&A)const{return Vel;}
void AFoeSpider::Knock(const FVector&V,float Power)
{
	// a real tumble: she leaves the ground with the blow's speed and a spin from where it landed
	if(St==Latched)return;Ends(false);Tumbles++;Vl=V.GetClampedToMaxSize(1100)*.75f+FVector(0,0,240+Power*.18f);const FVector Ax=FVector::CrossProduct(FVector::UpVector,V).GetSafeNormal();Spn=(Ax.IsNearlyZero()?FVector::ForwardVector:Ax)*(7+Power*.006f)+FMath::VRand()*2.5f;HopT=1;To(Tumble);UGSound(this,"woodlouse_flip",Ctr,1);if(auto*G=AGoo::Get(GetWorld()))G->Dust(GetActorLocation(),FVector::UpVector,420,10,22);
}
void AFoeSpider::Struck(const FVector&At,const FVector&V,float Sp,bool bFrost)
{
	auto*Jy=J();if(!Jy||St==Latched||St==Pounce||St==Tumble||HitCool>0)return;
	if(St==OnBack&&StT>.3f&&Sp>25&&Sp<300&&!Jy->In.Move.IsNearlyZero()){HitCool=1;bThanks=true;UGSound(this,"leaf_brush",Ctr,.5f,2.4f);To(Flip);return;}   // a helping shove
	HitCool=.35f;const float Big=FMath::Clamp(Jy->Size,.6f,4.f);
	FVector Dir=(Ctr-Jy->Com()).GetSafeNormal2D();const float Ram=470/FMath::Sqrt(Big);   // a heavy body needs less speed
	UE_LOG(LogUG,Display,TEXT("spider struck %.0f (ram at %.0f) state %d"),Sp,Ram,(int)St);
	if(Sp>Ram||(St==Miss&&Sp>260)){Knock(Dir*FMath::Max(Sp,350.f),Sp);return;}
	if(bFrost||Jy->Essence==EEssence::Frost){Ends(false);Hop(GetActorLocation()+Dir*170,.22f);To(Shiver);return;}
	if(Sp>40&&St!=OnBack&&St!=Flip&&St!=Gummed){Ends(false);Hop(GetActorLocation()+Dir*(90+30*Big),.2f);To(Startle);UGSound(this,"leaf_brush",Ctr,.4f,2.2f);}
}
void AFoeSpider::ThrowOff(int32 Why,const FVector&V,bool bGiveBack)
{
	Offs++;OffMask|=1<<Why;UE_LOG(LogUG,Display,TEXT("spider off %d (mask %d) drunk %.3f"),Why,OffMask,Drunk);
	if(bGiveBack&&Drunk>.02f){auto*B=GetWorld()->SpawnActor<AFoeBit>(Ctr+FVector(0,0,20),FRotator::ZeroRotator);if(B)B->Fill(Drunk,-V*.25f+FVector(RR(-80,80),RR(-80,80),260));Drunk=0;}
	Ends(true);Vl=V+FVector(0,0,280);Spn=FMath::VRand()*9;Head->SetCollisionEnabled(ECollisionEnabled::QueryOnly);Abdomen->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	if(Why==2){To(Gummed);FVector Out;if(!Ground(Ctr+V.GetSafeNormal2D()*90,FVector::UpVector,Out)&&!Ground(Ctr,FVector::UpVector,Out))Out=Home;HopFrom=Ctr-FVector(0,0,Spd::Pivot.Z*U);HopTo=Out;HopT=0;N=FVector::UpVector;}else To(Tumble);
}
void AFoeSpider::Think(float Dt,AJelly*Jy)
{
	const FVector Me=GetActorLocation(),Jc=Jy->Com(),Jv=Jy->Vel();const float Js=Jy->Size,Rj=50*Js,Dj=FVector::Dist(Jc,Ctr);const bool Hidden=Calm(this);
	const bool Frosty=Jy->Essence==EEssence::Frost,Lit=Jy->Essence==EEssence::Glow;
	float FaceAt=1e9f;FVector Want=Me;float Speed=0;bool Walking=false;
	auto Face=[&](const FVector&A){FaceAt=(A-Me).Rotation().Yaw;};
	// moods that override whatever she was doing
	const bool Busy=St==Pounce||St==Latched||St==Tumble||St==OnBack||St==Flip||St==Gummed;
	if(!Busy)
	{
		if(WetAt(Me)>.45f&&St!=Flee){Ends(false);FVector d=(Home-Me).GetSafeNormal2D();if(d.IsNearlyZero())d=FVector::ForwardVector;Hop(Me+d*240,.3f);To(Flee);}
		else if(Js>=3.5f&&Dj<1100+Rj&&St!=Flee){Ends(false);To(Flee);}
		else if(Lit&&Dj<620+Rj&&St!=Gaze&&St!=Crouch){Ends(false);To(Gaze);}
		else if(Js>=1.7f&&Js<3.5f&&Dj<900+Rj&&(St==Day||St==Notice||St==Stalk)&&Sees(Jy)){To(Dance);}
	}
	switch(St){
	case Day:
	{
		ActT+=Dt;Bask=Ease(Bask,0,Dt,3);Lower=Ease(Lower,0,Dt,4);
		const bool Near_=Dj<(800+Rj)&&FMath::Abs(Jc.Z-Me.Z)<260;
		if(!Hidden&&Near_&&Js<1.7f&&Cool<=0&&StT>.4f&&Sees(Jy)){To(Notice);break;}
		if(ActT>ActLen){SetAct((Act+1)%NumAct,RR(7,11));break;}
		if((Act==ASilk||Act==ABask||Act==ADrink)&&FVector::Dist2D(Me,Spot)>(Act==ASilk?90:30)){Want=Spot;Speed=130;Walking=true;Face(Spot);break;}
		if(Act==ALook){if(FMath::Fmod(ActT,2.6f)<Dt)Face(Me+FRotator(0,Yaw+RR(-80,80),0).Vector()*100);}
		else if(Act==AGroom){Lower=.25f;}
		else if(Act==ASilk)
		{	// round and round the nest, a thread at every few steps
			const float a=ActT*1.3f;Want=Spot+FVector(FMath::Cos(a),FMath::Sin(a),0)*62;Speed=110;Walking=true;Face(Want);SilkT-=Dt;
			if(SilkT<=0){SilkT=.22f;const FVector A=Me-GetActorForwardVector()*30+FVector(0,0,3),B=Spot+FVector(FMath::Cos(a+2.4f),FMath::Sin(a+2.4f),0)*RR(30,75)+FVector(0,0,RR(2,16));const FVector d=B-A;Nest->UpdateInstanceTransform(NestN++%60,FTransform(FRotationMatrix::MakeFromZ(d.GetSafeNormal()).ToQuat(),(A+B)*.5f,FVector(.006f,.006f,d.Size()/100)),true,true,true);}
		}
		else if(Act==ABask){Bask=Ease(Bask,1,Dt,2);FHitResult H;Face(Me+FVector(-100,-60,0));}
		else if(Act==ADrink){Lower=Ease(Lower,1,Dt,5);Face(Spot+FVector(1,0,0));Drop->SetVisibility(true);Drop->SetWorldLocation(Me+GetActorForwardVector()*34+FVector(0,0,4));Drop->SetWorldScale3D(FVector(.14f,.14f,.11f)*FMath::Max(.15f,1-ActT/ActLen));}
		break;
	}
	case Notice:
		Face(Jc);Bask=Ease(Bask,0,Dt,6);Lower=Ease(Lower,0,Dt,6);Glint=1;
		if(StT>.8f){if(!bMet&&Jv.Size()<60&&Dj<900+Rj){bMet=true;StudyT=0;To(Study);}else To(Stalk);}break;
	case Study:
	{	// he has never seen himself before: up close, head on one side, one leg raised, straightening his brows
		Face(Jc);StudyT+=Dt;Jy->LookAt=Ctr;Jy->LookAtWeight=1;Glint=.5f;
		if(Jv.Size()>230){Hop(Me-(Jc-Me).GetSafeNormal2D()*150,.22f);To(Startle);break;}
		if(FVector::Dist2D(Jc,Me)>Rj+78&&StT<4){Want=Jc;Speed=FMath::Sin(StT*5)>-.3f?150:0;Walking=Speed>0;}
		if(StT>6.5f){Cool=1.5f;To(Stalk);}break;
	}
	case Thank:
		// a bow, the only one he gives
		Face(Jc);Lower=Ease(Lower,StT<1.2f?1.f:0.f,Dt,7);if(StT>2){Lower=0;Cool=30;To(Retreat);}break;
	case Stalk:
	{
		if(bWatched){WatchT+=Dt;if(WatchT>7){WatchT=0;Ends(false);To(Retreat);}break;}   // frozen: not a leg, not a degree
		WatchT=FMath::Max(0.f,WatchT-Dt);
		if(Dj>1500+Rj){Gone+=Dt;if(Gone>2){Gone=0;To(Day);break;}}else Gone=0;
		const bool Air=Jy->AirTime>.22f;const FVector Prey=Air&&!ShadowAt.IsZero()?ShadowAt:Jc;Face(Prey);
		const float Flat=FVector::Dist2D(Prey,Me);
		if(Flat>520+Rj*.6f){Want=Prey;Speed=Jv.Size2D()>80?360:230;Walking=true;}
		else if(Flat<190+Rj){Want=Me-(Prey-Me).GetSafeNormal2D()*200;Speed=200;Walking=true;Face(Prey);}
		if(Walking&&WetAt(Me+(Want-Me).GetSafeNormal2D()*90)>.3f)Walking=false;
		if(!Hidden&&StT>.45f&&Cool<=0&&Flat<690+Rj*.4f&&Flat>110&&FMath::Abs(Prey.Z-Me.Z)<300&&WetAt(Prey-FVector(0,0,Rj))<.6f&&May(this)&&(Air||Sees(Jy))){bShadowAim=Air&&!ShadowAt.IsZero();if(bShadowAim)Shadows++;To(Crouch);}
		break;
	}
	case Crouch:
	{
		const FVector Prey=bShadowAim?ShadowAt:Jc;Face(Prey);Crouched=Ease(Crouched,1,Dt,9);CrouchSeen+=Dt;
		Jy->LookAt=Ctr;Jy->LookAtWeight=FMath::Min(1.f,StT*4);        // your own eyes warn you
		if(Js>=1.7f||Frosty||WetAt(Prey-FVector(0,0,Rj))>.65f){Ends(false);To(Retreat);break;}
		if(StT>.72f)
		{	// she leads you as if you moved no faster than the prey she knows
			const FVector Lead=Jv.GetClampedToMaxSize2D(260);FVector Tg=Prey;float Th=FMath::DegreesToRadians(34.f),Vv=800,Tf=.6f;
			for(int it=0;it<3;it++){Tg=Prey+FVector(Lead.X,Lead.Y,0)*(bShadowAim?0:Tf);FVector d=Tg-Ctr;float Flat=FMath::Clamp((float)d.Size2D(),120.f,720.f);d=d.GetSafeNormal2D()*Flat+FVector(0,0,d.Z);Tg=Ctr+d;float Drop_=Flat*FMath::Tan(Th)-d.Z;if(Drop_<60){Th=FMath::DegreesToRadians(45.f);Drop_=FMath::Max(60.f,Flat-(float)d.Z);}Vv=FMath::Min(1400.f,FMath::Sqrt(980*Flat*Flat/(2*FMath::Square(FMath::Cos(Th))*Drop_)));Tf=Flat/(Vv*FMath::Cos(Th));}
			const FVector d=(Tg-Ctr).GetSafeNormal2D();Vl=d*Vv*FMath::Cos(Th)+FVector(0,0,Vv*FMath::Sin(Th));Aim=Tg;Anchor=Me+FVector(0,0,6);Yaw=d.Rotation().Yaw;Pounces++;MinTell=FMath::Min(MinTell,CrouchSeen);HopT=1;LineT=4;To(Pounce);UGSound(this,"jump_2",Ctr,.7f,1.3f);if(auto*G=AGoo::Get(GetWorld()))G->Dust(Me,FVector::UpVector,260,5,16);
		}
		break;
	}
	case Pounce:
	{
		Crouched=Ease(Crouched,0,Dt,14);
		Head->SetCollisionEnabled(ECollisionEnabled::NoCollision);Abdomen->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Vl.Z-=980*Dt;FVector C=Ctr,Nx=C+Vl*Dt;Jy->LookAt=C;Jy->LookAtWeight=1;
		const FVector Near_=FMath::ClosestPointOnSegment(Jc,C,Nx);
		if(FVector::Dist(Near_,Jc)<Rj+22&&Jy->Melt<.5f)
		{
			Hits++;LatchDir=(Near_-Jc).GetSafeNormal();if(LatchDir.IsNearlyZero())LatchDir=FVector::UpVector;Allow=Jy->SizeGoal*.2f;Drunk=0;ClenchT=0;bSplatWall=false;PrevJV=Jv;To(Latched);UGSound(this,"grab_2",Jc,1);if(auto*S=AStory::Get(GetWorld())){S->Hint=TEXT("The spider's got you! Hold R to shake it off.");S->HintT=5.5f;}UGSound(this,"hurt",Jc,.7f);
			Jy->Kick(Vl.GetSafeNormal2D()*180);if(auto*G=AGoo::Get(GetWorld()))G->Burst(Near_,LatchDir,260,14,.4f,2.2f,Jv*.3f);
			if(auto*S=AStory::Get(GetWorld()))S->Note("jumper",TEXT("Jumping spider! If she grabs me I'll hold R and wriggle out."));break;
		}
		FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(FoeLeap),false,this);Q.AddIgnoredActor((const AActor*)Jy);
		if(GetWorld()->SweepSingleByChannel(H,C,Nx,FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(11),Q)&&!H.bStartPenetrating)
		{
			UE_LOG(LogUG,Display,TEXT("spider leap meets %s n=%s after %.2f"),*GetNameSafe(H.GetActor()),*H.ImpactNormal.ToCompactString(),StT);
			if(H.ImpactNormal.Z>.6f){SetActorLocation(H.Location-FVector(0,0,11));N=FVector::UpVector;Vl=FVector::ZeroVector;Misses++;Ends(false);To(Miss);UGSound(this,"thud_wood",H.ImpactPoint,.3f,1.8f);if(auto*G=AGoo::Get(GetWorld()))G->Dust(H.ImpactPoint,FVector::UpVector,300,7,18);break;}
			Vl=(Vl-H.ImpactNormal*FVector::DotProduct(Vl,H.ImpactNormal))*.6f;Nx=H.Location+H.ImpactNormal*2;
		}
		SetActorLocation(Nx-FVector(0,0,Spd::Pivot.Z*U));Ctr=Nx;
		if(StT>3||Nx.Z<-4000){Misses++;Ends(false);Relocate(Home,Yaw);}
		break;
	}
	case Latched:
	{
		Jy->LookAt=Ctr+FVector(0,0,10);Jy->LookAtWeight=1;
		// she scrambles to the top and drinks
		LatchDir=FMath::VInterpNormalRotationTo(LatchDir,FVector(LatchDir.X*.4f,LatchDir.Y*.4f,1).GetSafeNormal(),Dt,150);
		const float Got=Take(Jy,FMath::Min(Allow,Jy->SizeGoal*.035f*Dt));Allow-=Got;Drunk+=Got;
		if(FMath::Fmod(StT,.9f)<Dt){Jy->Kick(FMath::VRand()*50);UGSound(this,"dew_2",Ctr,.35f,.7f);if(auto*G=AGoo::Get(GetWorld()))G->Burst(Ctr-LatchDir*14,LatchDir,120,3,.3f,1.1f,Jv*.5f);}
		if(Jy->In.Clench)ClenchT+=Dt;else ClenchT=FMath::Max(0.f,ClenchT-Dt*2);
		// a wall met hard: the jelly stops short and she does not
		bool Wall=bSplatWall;const FVector Lost=PrevJV-Jv;if(!Wall&&Lost.Size2D()>330&&StT>.25f){for(const auto&c:Jy->Body.Contacts)if(c.Valid&&FMath::Abs(c.N.z)<.55f){Wall=true;break;}}
		const FVector Fling=(LatchDir*380+PrevJV*.45f);bSplatWall=false;
		if(Jy->Melt>.5f){ThrowOff(4,FVector(0,0,-60));break;}
		if(Frosty){ThrowOff(3,Fling*.7f);break;}
		if(Jy->Essence==EEssence::Honey&&StT>.3f){UGSound(this,"peel_2",Ctr,1);ThrowOff(2,Fling*.3f);break;}
		if(ClenchT>.28f){ThrowOff(0,Fling+FVector(0,0,160));UGSound(this,"cork_pop",Ctr,.8f);break;}
		if(Wall&&StT>.2f){ThrowOff(1,Fling);break;}
		PrevJV=Jv;
		if(Allow<=.001f&&StT>2||StT>7){Drunk=0;Ends(true);Vl=LatchDir*260+FVector(0,0,300);Head->SetCollisionEnabled(ECollisionEnabled::QueryOnly);Abdomen->SetCollisionEnabled(ECollisionEnabled::QueryOnly);Cool=9;FVector d=(Home-Me).GetSafeNormal2D();HopFrom=Ctr-FVector(0,0,Spd::Pivot.Z*U);FVector Out;HopTo=Ground(Jc+d*(Rj+220),FVector::UpVector,Out)?Out:Home;HopT=0;To(Retreat);}
		break;
	}
	case Miss:
		// off balance: skids, scrabbles, cannot do a thing
		if(StT>1.2f)To(Retreat);break;
	case Tumble:
	{
		Vl.Z-=980*Dt;FVector C=Ctr,Nx=C+Vl*Dt;FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(FoeRoll),false,this);Q.AddIgnoredActor((const AActor*)Jy);bool Down_=false;
		if(GetWorld()->SweepSingleByChannel(H,C,Nx,FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(22),Q))
		{
			if(H.bStartPenetrating)Nx=C+H.Normal*(H.PenetrationDepth+1);
			else{const float Vn=FVector::DotProduct(Vl,H.ImpactNormal);Nx=H.Location+H.ImpactNormal*.6f;Vl-=H.ImpactNormal*Vn*1.4f;if(H.ImpactNormal.Z>.6f){Down_=true;Vl.X*=FMath::Exp(-7*Dt);Vl.Y*=FMath::Exp(-7*Dt);Spn*=FMath::Exp(-6*Dt);if(Vn<-260)UGSound(this,"thud_wood",Nx,.5f,1.6f);}else Spn*=.8f;}
		}
		Ctr=Nx;const float W=Spn.Size();if(W>.01f)Qn=(FQuat(Spn/W,W*Dt)*Qn).GetNormalized();
		SetActorLocation(Nx-FVector(0,0,Spd::Pivot.Z*U));
		if(Down_&&Vl.Size()<120&&StT>.45f){FVector Out;if(Ground(Ctr,FVector::UpVector,Out))SetActorLocation(Out);N=FVector::UpVector;Vl=FVector::ZeroVector;To(OnBack);}
		if(Nx.Z<-4000||StT>6)Relocate(Home,Yaw);
		break;
	}
	case OnBack:
		if(StT>(Jy->Size>1.6f?2.4f:1.8f))To(Flip);break;
	case Flip:
		if(StT>.38f){Cool=FMath::Max(Cool,3.f);if(bThanks){bThanks=false;To(Thank);}else if(Frosty)To(Shiver);else To(Retreat);}break;
	case Gummed:
		Lower=1;if(FMath::Fmod(StT,.6f)<Dt)if(auto*G=AGoo::Get(GetWorld()))G->Dust(Ctr,FVector::UpVector,40,2,8,FLinearColor(.8f,.45f,.05f));
		if(StT>7){Lower=0;To(Day);SetAct(AGroom,9);}break;
	case Retreat:
		Lower=Ease(Lower,0,Dt,4);if(HopT>=1){if(FVector::Dist2D(Me,Home)>60){Want=Home;Speed=260;Walking=true;Face(Home);}else Face(Jc);}
		if(StT>2.5f&&Cool<=0&&!Hidden&&Js<1.7f&&Dj<900+Rj&&Sees(Jy))To(Notice);else if(StT>4&&(FVector::Dist2D(Me,Home)<80||StT>9))To(Day);break;
	case Dance:
	{	// too big to eat, not too big to argue with: front legs up, side to side, keeping her distance
		Face(Jc);if(Js<1.7f){To(Stalk);break;}if(Dj>1150+Rj){To(Day);break;}
		const FVector Away=(Me-Jc).GetSafeNormal2D(),Sd=FVector::CrossProduct(FVector::UpVector,Away);const float Keep=330+Rj*1.6f;
		if(Dj<Keep){Want=Me+Away*220;Speed=330;Walking=true;}else{Want=Me+Sd*(FMath::Sin(StT*3.1f)>0?80.f:-80.f);Speed=95;Walking=true;}
		break;
	}
	case Flee:
	{
		const FVector From=Js>=3.5f||WetAt(Me)<.3f?Jc:Me+GetActorForwardVector()*100;FVector Away=(Me-From).GetSafeNormal2D();if(FVector::Dist2D(Me,Home)>900)Away=(Away+(Home-Me).GetSafeNormal2D()*1.2f).GetSafeNormal2D();
		if(HopT>=1){Want=Me+Away*300;Speed=520;Walking=true;Face(Want);if(FMath::Fmod(StT,.9f)<Dt)Hop(Me+Away*230,.28f);}
		if(StT>1.5f&&Dj>1200+Rj&&Js>=3.5f){Cool=6;To(Day);}else if(StT>2&&Js<3.5f&&WetAt(Me)<.3f){To(Retreat);}break;
	}
	case Startle:
		Face(Jc);if(StT>1.1f)To(Js>=1.7f?Dance:Day);break;
	case Shiver:
		Face(Jc);Lower=Ease(Lower,.8f,Dt,6);if(StT>2.2f){Lower=0;To(Retreat);}break;
	case Gaze:
	{	// foxfire: she cannot take her eyes off it
		Face(Jc);Glint=1;if(!Lit||Dj>800+Rj){Cool=2;To(Day);break;}
		if(Dj>230+Rj&&!bWatched){Want=Jc;Speed=90;Walking=true;}else if(Dj<150+Rj){Want=Me-(Jc-Me).GetSafeNormal2D()*100;Speed=150;Walking=true;}
		break;
	}}
	// locomotion: turn on the spot, or walk
	if(HopT<1)
	{
		HopT=FMath::Min(1.f,HopT+Dt/(St==Retreat&&StT<1?.45f:.24f));const FVector A=FMath::Lerp(HopFrom,HopTo,HopT)+FVector(0,0,FMath::Sin(HopT*UE_PI)*55);SetActorLocation(A);if(FaceAt<1e8f)Yaw=FMath::RInterpTo(FRotator(0,Yaw,0),FRotator(0,FaceAt,0),Dt,12).Yaw;SetActorRotation(FRotationMatrix::MakeFromXZ(FRotator(0,Yaw,0).Vector(),FVector::UpVector).ToQuat());N=FVector::UpVector;
	}
	else if(Walking&&St!=Pounce&&St!=Tumble)
	{
		Walk(Dt,Want,Speed,420);
	}
	else if(FaceAt<1e8f&&St!=Pounce&&St!=Tumble&&St!=Latched&&St!=OnBack&&St!=Flip)
	{
		const float dy=FMath::FindDeltaAngleDegrees(Yaw,FaceAt);if(FMath::Abs(dy)>4||St==Crouch){Yaw+=FMath::Clamp(dy,-300*Dt,300*Dt);const FVector F=FRotator(0,Yaw,0).Vector();SetActorLocationAndRotation(Me,FRotationMatrix::MakeFromXZ((F-N*FVector::DotProduct(F,N)).GetSafeNormal(),N).ToQuat());}
	}
}
void AFoeSpider::Tick(float Dt)
{
	Super::Tick(Dt);Dt=FMath::Min(Dt,.033f);auto*Jy=J();if(!Jy)return;const float Dj=FVector::Dist(Jy->Com(),GetActorLocation());
	if(Dj>3800+50*Jy->Size&&(St==Day||St==Retreat)&&!bFirst){Vel=FVector::ZeroVector;return;}
	FCost Cost;StT+=Dt;Cool-=Dt;HitCool-=Dt;Jy->LookAtWeight=FMath::Max(0.f,Jy->LookAtWeight-Dt*3);   // eyes drift back when nothing holds them
	Glint=FMath::Max(0.f,Glint-Dt*.6f);
	if(!bBound){bBound=true;Jy->OnEvent.AddWeakLambda(this,[this](const FJellyEvent&E){if(E.Kind==FJellyEvent::Splat){if(St==Latched&&FMath::Abs(E.N.Z)<.65f&&E.Power>180)bSplatWall=true;else if(St!=Latched&&St!=Pounce&&St!=Tumble&&E.Power>650&&FVector::Dist(E.P,Ctr)<130+50*this->J()->Size)Knock((Ctr-E.P).GetSafeNormal2D()*E.Power*.6f,E.Power*.6f);}});}
	Ctr=St==Tumble||St==Pounce?Ctr:GetActorLocation()+N*(Spd::Pivot.Z*U);
	bWatched=Watched(Jy);
	// shadows: she cannot resist one that moves
	ShadowT-=Dt;if(ShadowT<=0){ShadowT=.1f;ShadowAt=FVector::ZeroVector;if(Jy->AirTime>.15f){FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(FoeShadow),false,this);Q.AddIgnoredActor((const AActor*)Jy);FVector Sun=FVector(.45f,.3f,.84f);for(TActorIterator<ADirectionalLight>It(GetWorld());It;++It){Sun=-It->GetActorForwardVector();break;}if(GetWorld()->LineTraceSingleByChannel(H,Jy->Com()-Sun*(55*Jy->Size),Jy->Com()-Sun*1400,ECC_GameTraceChannel1,Q))ShadowAt=H.ImpactPoint;}}
	const FVector Before=GetActorLocation();const float YawBefore=Yaw;
	Think(Dt,Jy);
	const FVector Me=GetActorLocation();
	// eight careful feet, a drumming before the leap, then the leap itself
	if(StT==0&&St==Crouch)UGSound(this,"spider_thrum",Me,.8f);if(StT==0&&St==Pounce)UGSound(this,"spider_pounce",Me,.9f);
	if(St!=Pounce&&St!=Tumble&&St!=Latched&&FVector::Dist2D(Me,Before)>Dt*50&&FMath::Fmod(GetWorld()->GetTimeSeconds(),.14f)<Dt)UGSound(this,"spider_step",Me,.7f);
	if(bWatched&&St==Stalk&&StT>.05f)WatchMoved=FMath::Max(WatchMoved,(float)FVector::Dist(Me,Before)+FMath::Abs(Yaw-YawBefore));
	Vel=(Me-LastAt)/FMath::Max(Dt,.001f);if(Vel.Size()>2500)Vel=FVector::ZeroVector;LastAt=Me;
	// anything you fling at her counts
	Scan-=Dt;if(Scan<=0&&St!=Tumble&&St!=Latched&&St!=OnBack){Scan=.06f;TArray<FOverlapResult> Ov;FCollisionQueryParams Q(SCENE_QUERY_STAT(FoeFling),false,this);Q.AddIgnoredActor((const AActor*)Jy);FCollisionObjectQueryParams O;O.AddObjectTypesToQuery(ECC_PhysicsBody);O.AddObjectTypesToQuery(ECC_WorldDynamic);if(GetWorld()->OverlapMultiByObjectType(Ov,Ctr,FQuat::Identity,O,FCollisionShape::MakeSphere(70),Q))for(auto&R:Ov){auto*C=R.GetComponent();if(C&&C->IsSimulatingPhysics()&&C->GetPhysicsLinearVelocity().Size()>330){Knock(C->GetPhysicsLinearVelocity(),C->GetPhysicsLinearVelocity().Size());break;}}
		if(St!=Pounce&&(St==Day||St==Stalk)&&Dj<40+50*Jy->Size&&HitCool<=0)Struck(Ctr,Jy->Vel(),Jy->Vel().Size(),Jy->Essence==EEssence::Frost);
		if(St!=Pounce&&St!=Tumble&&Solid(GetWorld(),Ctr+FVector(0,0,6),9,this))Overlaps++;}
	Body(Dt,Jy);bFirst=false;
}
void AFoeSpider::Body(float Dt,AJelly*Jy)
{
	const float Js=Jy->Size;const FVector Jc=Jy->Com();
	// the frame she is drawn in
	FQuat Want=GetActorQuat();
	if(St==Latched){const FVector Up=LatchDir;FVector F=FVector::VectorPlaneProject(Jy->Cam->GetComponentLocation()-Jc,Up).GetSafeNormal();if(F.IsNearlyZero())F=FVector::ForwardVector;Want=FRotationMatrix::MakeFromXZ(F,Up).ToQuat();Qn=FQuat::Slerp(Qn,Want,1-FMath::Exp(-12*Dt));Ctr=Jc+LatchDir*(50*Js*.96f+12);SetActorLocation(Ctr-LatchDir*(Spd::Pivot.Z*U));}
	else if(St==Pounce){const FVector F=Vl.GetSafeNormal();Qn=FQuat::Slerp(Qn,FRotationMatrix::MakeFromXZ(F,FVector::UpVector).ToQuat(),1-FMath::Exp(-14*Dt));}
	else if(St==OnBack){const FQuat Back=FRotator(0,Yaw,180).Quaternion();Qn=FQuat::Slerp(Qn,Back,1-FMath::Exp(-9*Dt));Ctr=GetActorLocation()+FVector(0,0,.50f*U+FMath::Sin(StT*17)*1.2f);Qn=Qn*FQuat(FVector::ForwardVector,FMath::Sin(StT*11)*Dt*1.4f);}
	else if(St==Flip){const float f=FMath::SmoothStep(0.f,.38f,StT);Qn=FQuat::Slerp(FRotator(0,Yaw,180).Quaternion(),FRotator(0,Yaw,0).Quaternion(),f);Ctr=GetActorLocation()+FVector(0,0,FMath::Lerp(.50f,Spd::Pivot.Z,f)*U+FMath::Sin(f*UE_PI)*34);N=FVector::UpVector;}
	else if(St!=Tumble){Qn=FQuat::Slerp(Qn,Want,1-FMath::Exp(-30*Dt));Ctr=GetActorLocation()+N*(Spd::Pivot.Z*U);}
	if(bFirst)Qn=Want;
	// posture
	const float Breathe=FMath::Sin(Clock*2.2f)*.012f;float Sink=Crouched*.16f+Bask*.30f+Lower*.20f,Pitch=-Crouched*8+Lower*10,Wob=0;
	if(St==Miss){Wob=18*FMath::Sin(StT*19)*FMath::Exp(-1.8f*StT);Sink+=.25f*FMath::Exp(-2*StT);Pitch+=14*FMath::Exp(-2*StT);}
	if(St==Shiver)Wob=3.5f*FMath::Sin(Clock*47);
	if(St==Dance){Wob=7*FMath::Sin(StT*3.1f);Pitch-=12;}
	if(St==Gaze)Wob=14*FMath::Sin(StT*1.3f);
	const FQuat Qb=Qn*FRotator(-Pitch,0,Wob).Quaternion();const FVector Cb=Ctr-Qn.GetUpVector()*(Sink*U);
	auto Wd=[&](const FVector&A){return Cb+Qb.RotateVector((A-Spd::Pivot)*U);};
	// the head turns in quick little jumps, then holds
	Sacc-=Dt;const bool Frozen=St==Stalk&&bWatched;
	if(Sacc<=0&&!Frozen)
	{
		Sacc=St==Day?RR(.5f,1.6f):RR(.14f,.45f);
		if(St==Day&&Act==ALook){WantY=RR(-50,50);WantP=RR(-8,18);}
		else if(St==Day){WantY=RR(-12,12);WantP=Act==ADrink?-14:RR(-4,6);}
		else if(St==Tumble||St==OnBack||St==Flip){WantY=RR(-20,20);WantP=0;}
		else{const FVector L=Qn.UnrotateVector((St==Stalk&&!ShadowAt.IsZero()?ShadowAt:Jc)-Ctr);WantY=FMath::Clamp((float)FMath::RadiansToDegrees(FMath::Atan2(L.Y,L.X))+RR(-4,4),-42.f,42.f);WantP=FMath::Clamp((float)FMath::RadiansToDegrees(FMath::Atan2(L.Z,L.Size2D()))+RR(-3,3),-22.f,30.f);}
	}
	const float WantR=St==Study?(FMath::Sin(StT*1.7f)>0?27.f:-27.f):(St==Gaze||(St==Stalk&&WatchT>3))?22*FMath::Sin(Clock*.9f):(St==Day&&Act==ALook?10*FMath::Sin(Clock*.6f):0);
	if(!Frozen){HeadY=Ease(HeadY,WantY,Dt,24);HeadP=Ease(HeadP,WantP,Dt,24);HeadR=Ease(HeadR,WantR,Dt,8);}
	const FQuat Qh=Qb*FRotator(HeadP,HeadY,HeadR).Quaternion();const FVector Neck(.0f,0,.80f);const FVector Hc=Wd(Neck);
	auto Wh=[&](const FVector&A){return Hc+Qh.RotateVector((A-Neck)*U);};
	const bool Sf=CVarSoft.GetValueOnGameThread()!=0;
	const FVector Sc(K);
	Head->SetWorldTransform(FTransform(Qh,Wh(FVector::ZeroVector),Sc));Soft->SetWorldTransform(FTransform(Qh,Wh(FVector::ZeroVector),Sc));
	if(Sf!=bSoft||bFirst){bSoft=Sf;Head->SetVisibility(!Sf);Abdomen->SetVisibility(!Sf);for(auto&C:Palps)C->SetVisibility(!Sf);Soft->SetVisibility(Sf);}
	Soft->SetCollisionEnabled(Sf&&Head->GetCollisionEnabled()!=ECollisionEnabled::NoCollision?ECollisionEnabled::QueryOnly:ECollisionEnabled::NoCollision);
	Abd=Ease(Abd,Crouched*-16+(St==Dance?10*FMath::Sin(StT*22):0)+(St==Day&&Act==ASilk?14:0)+(St==Pounce?8:0),Dt,14);
	Abdomen->SetWorldTransform(FTransform(Qb*FRotator(Abd+Breathe*90,St==Day&&Act==ASilk?8*FMath::Sin(Clock*9):0,0).Quaternion(),Wd(FVector(-.46f,0,.80f)),Sc*(1+Breathe)));
	for(int s=0;s<2;s++)
	{
		const float sg=s?1.f:-1.f;float Tap=0,Out=0;
		if((St==Day&&Act==AGroom)||(St==Study&&StT>4))Tap=26*FMath::Sin(Clock*11+s*3.14f);else if(St==Day&&Act==ADrink)Tap=18*FMath::Sin(Clock*14+s*3.14f);else if(St==Crouch||St==Dance)Out=18;else Tap=(FMath::Sin(Clock*.7f+s)>.6f?14*FMath::Sin(Clock*13+s*2):0);
		Palps[s]->SetWorldTransform(FTransform(Qh*FRotator(Tap,sg*(6+Out),0).Quaternion(),Wh(FVector(.68f,sg*.24f,.74f)),FVector(K,K*sg,K)));
		Eyes[s]->SetWorldTransform(FTransform(Qh,Wh(FVector(.70f,sg*.235f,1.00f)),Sc*1.3f));
		if(EyeMat.IsValidIndex(s)){const float Flick=Glint>0||St==Crouch?FMath::Sin(Clock*23+s)*.16f:FMath::Sin(Clock*5.3f+s*2.1f)*.06f;EyeMat[s]->SetVectorParameterValue("Look",FLinearColor((WantY-HeadY)*.02f+Flick-sg*.05f,FMath::Sin(Clock*1.7f+s)*.14f,.55f+.45f*FMath::Max(Glint,Crouched),0));}
	}
	LegPose(Dt,Jy,U);
	// the drag line she leaves in the air, and lets sag after
	LineT-=Dt;const bool Show=LineT>0&&Pounces>0;
	if(Show){const FVector End_=(St==Pounce||StT<.1f)?Wd(FVector(-1.6f,0,.74f)):GetActorLocation()+FVector(0,0,3);const float Sag=St==Pounce?6:FMath::Min(60.f,(4-LineT)*40);FVector Prev=Anchor;for(int i=1;i<=10;i++){const float f=i/10.f;FVector A=FMath::Lerp(Anchor,End_,f)-FVector(0,0,FMath::Sin(f*UE_PI)*Sag);const FVector d=A-Prev;Line->UpdateInstanceTransform(i-1,FTransform(FRotationMatrix::MakeFromZ(d.GetSafeNormal()).ToQuat(),(A+Prev)*.5f,FVector(.008f,.008f,d.Size()/100)),true,false,true);Prev=A;}Line->MarkRenderStateDirty();}
	else if(LineT>-1){for(int i=0;i<10;i++)Line->UpdateInstanceTransform(i,FTransform(FQuat::Identity,FVector(0,0,-90000),FVector(.0001f)),true,false,true);Line->MarkRenderStateDirty();LineT=-2;}
}
void AFoeSpider::LegPose(float Dt,AJelly*Jy,float Un)
{
	const FVector Up=Qn.GetUpVector();const float Js=Jy->Size;const FVector Jc=Jy->Com();
	const bool Air=St==Pounce||St==Tumble||HopT<1||St==Flip,Back=St==OnBack,Ride_=St==Latched;const bool Frozen=St==Stalk&&bWatched;
	const FQuat Qb=Qn*FRotator(Crouched*8-Lower*10,0,0).Quaternion();const FVector Cb=Ctr-Up*((Crouched*.16f+Bask*.30f+Lower*.20f)*Un);
	auto Wd=[&](const FVector&A){return Cb+Qb.RotateVector((A-Spd::Pivot)*Un);};
	bool Moving[2]={false,false};for(int i=0;i<8;i++)if(Legs[i].T<1)Moving[((i/2)+i%2)%2]=true;
	const FVector Sp=FVector::VectorPlaneProject(Vel,Up).GetClampedToMaxSize(600);
	for(int i=0;i<8;i++)
	{
		const int k=i/2,s=i%2?1:-1,g=(k+i%2)%2;FLeg&Lg=Legs[i];
		const FVector Hip=Wd(FVector(Hx[k],s*Hy[k],.62f));
		const float Flat=1+Bask*.14f;const FVector RestL(Fx[k]*Flat+Crouched*(k==3?-.2f:0),s*Fy[k]*Flat,0);
		FVector Foot;
		float Raise=0;if(St==Study&&k==0&&s>0&&StT>2)Raise=.6f+.25f*FMath::Sin(StT*7);if(k==0&&!(St==Study)){if(St==Crouch)Raise=.55f;else if(St==Dance)Raise=.75f+.25f*FMath::Sin(StT*6+s);else if(St==Startle)Raise=StT<.6f?.8f:0;else if(St==Day&&Act==AGroom)Raise=.6f;}
		Lg.Raise=Frozen?Lg.Raise:Ease(Lg.Raise,Raise,Dt,11);
		if(Air||Back||Ride_)
		{
			FVector A;
			if(Back){const float w=FMath::Sin(Clock*19+i*2.3f)*FMath::Exp(-.35f*StT);A=FVector(Fx[k]*.42f+w*.18f,s*(Fy[k]*.42f+w*.12f),.12f+.16f*FMath::Abs(FMath::Sin(Clock*13+i)));Foot=Wd(A);}   // curled over her belly, kicking
			else if(Ride_){A=FVector(Fx[k]*.72f,s*Fy[k]*.72f,.2f);Foot=Wd(A);const FVector d=(Foot-Jc).GetSafeNormal();Foot=Jc+d*(50*Js*.99f+FMath::Sin(Clock*7+i)*1.5f);}
			else if(St==Pounce){A=FVector(k<2?Fx[k]*1.2f:Fx[k]*1.25f,s*Fy[k]*.62f,k<2?1.15f:.55f);Foot=Wd(A);}
			else if(St==Flip){A=FVector(Fx[k]*.75f,s*Fy[k]*.75f,.25f);Foot=Wd(A);}
			else if(St==Tumble){const float w=FMath::Sin(Clock*27+i*1.9f);A=FVector(Fx[k]*.7f+w*.3f,s*Fy[k]*.7f,.5f+w*.45f);Foot=Wd(A);}
			else{A=FVector(Fx[k]*.85f,s*Fy[k]*.85f,.15f);Foot=Wd(A);}
			Lg.Foot=Foot;Lg.T=1;Lg.Down=false;
		}
		else
		{
			const FVector Des=GetActorLocation()+GetActorQuat().RotateVector(RestL*Un)+Sp*.05f;
			if(!Lg.Down){FVector Out;Lg.Foot=Ground(Des,Up,Out)?Out:Des;Lg.Down=true;Lg.T=1;}
			const float Err=FVector::Dist(Lg.Foot,Des);
			if(Lg.T>=1&&!Frozen&&Err>(Sp.Size()>40?15.f:9.f)&&(!Moving[1-g]||Err>46)){FVector Out;Lg.From=Lg.Foot;Lg.To=Ground(Des+Sp*.04f,Up,Out)?Out:Des;Lg.T=0;Moving[g]=true;}
			if(Lg.T<1&&!Frozen){Lg.T=FMath::Min(1.f,Lg.T+Dt/(Sp.Size()>300?.055f:.085f));Lg.Foot=FMath::Lerp(Lg.From,Lg.To,FMath::SmoothStep(0.f,1.f,Lg.T))+Up*(FMath::Sin(Lg.T*UE_PI)*13);}
			Foot=Lg.Foot;if(Err>130){Lg.Foot=Des;Lg.T=1;}
			if(Lg.Raise>.01f){const float Wig=St==Day&&Act==AGroom?FMath::Sin(Clock*9+s*1.6f):0;const FVector A=St==Day&&Act==AGroom?FVector(1.05f+.12f*Wig,s*(.20f+.16f*Wig),.95f+.25f*Wig):FVector(1.35f,s*(St==Dance?1.05f:.85f),1.85f+(St==Dance?.25f*FMath::Sin(StT*9+s):0));Foot=FMath::Lerp(Foot,Wd(A),Lg.Raise);}
		}
		// two bones to the ankle, the knee kept high, then the foot
		const float l1=L1*Un,l2=L2*Un,l3=L3*Un;const FVector Upl=Back?-FVector::UpVector:Qb.GetUpVector();const FVector In=FVector::VectorPlaneProject(Hip-Foot,Upl).GetSafeNormal();
		FVector Ankle=Foot+(Upl*.80f+In*.60f)*l3;FVector d=Ankle-Hip;float Ln=d.Size();const float Mx=(l1+l2)*.995f,Mn=FMath::Abs(l1-l2)+2;const FVector Dir=d/FMath::Max(Ln,.01f);
		if(Ln>Mx){Ln=Mx;Ankle=Hip+Dir*Ln;Foot=Ankle+(Foot-Ankle).GetSafeNormal()*l3;}else if(Ln<Mn){Ln=Mn;Ankle=Hip+Dir*Ln;}
		const float Along=(l1*l1-l2*l2+Ln*Ln)/(2*Ln),H=FMath::Sqrt(FMath::Max(0.f,l1*l1-Along*Along));FVector Kn=FVector::VectorPlaneProject(Upl,Dir).GetSafeNormal();if(Kn.IsNearlyZero())Kn=Qb.GetRightVector()*(float)s;
		const FVector Knee=Hip+Dir*Along+Kn*H;const float Thick=K*(k==0?1.2f:k==3?1.05f:.95f);
		auto Put=[&](int m,const FVector&A,const FVector&B,float Authored){const FVector v=B-A;const float l=v.Size();Seg[i*3+m]->SetWorldTransform(FTransform(FRotationMatrix::MakeFromXZ(v/FMath::Max(l,.01f),Upl).ToQuat(),A,FVector(l/(Authored*100),Thick,Thick)));};
		Put(0,Hip,Knee,.80f);Put(1,Knee,Ankle,.76f);Put(2,Ankle,Foot,.52f);
	}
}

// ================================================================ the centipede
namespace Cen{const float CK=.2f,Un=20,Gap=20;}   // authored metres to game units, segment spacing
using Cen::CK;using Cen::Un;using Cen::Gap;
AFoeCentipede::AFoeCentipede(){PrimaryActorTick.bCanEverTick=true;RootComponent=CreateDefaultSubobject<USceneComponent>("Root");RootComponent->SetMobility(EComponentMobility::Movable);}
void AFoeCentipede::BeginPlay()
{
	Super::BeginPlay();Fresh(GetWorld());
	auto Ism=[&](const TCHAR*M,int Cnt,bool Solid_){auto*I=NewObject<UInstancedStaticMeshComponent>(this);I->SetStaticMesh(Ms(M));I->SetMobility(EComponentMobility::Movable);I->SetupAttachment(RootComponent);I->SetUsingAbsoluteLocation(true);I->SetUsingAbsoluteRotation(true);I->SetUsingAbsoluteScale(true);I->SetGenerateOverlapEvents(false);I->SetCollisionEnabled(Solid_?ECollisionEnabled::QueryOnly:ECollisionEnabled::NoCollision);I->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);I->RegisterComponent();TArray<FTransform> A;A.Init(FTransform(FQuat::Identity,FVector(0,0,-90000),FVector(.0001f)),Cnt);I->AddInstances(A,false,true);return I;};
	auto Mk=[&](const TCHAR*M,bool Solid_){auto*C=NewObject<UStaticMeshComponent>(this);C->SetStaticMesh(Ms(M));C->SetMobility(EComponentMobility::Movable);C->SetupAttachment(RootComponent);C->SetUsingAbsoluteLocation(true);C->SetUsingAbsoluteRotation(true);C->SetUsingAbsoluteScale(true);C->SetGenerateOverlapEvents(false);C->SetCollisionEnabled(Solid_?ECollisionEnabled::QueryOnly:ECollisionEnabled::NoCollision);C->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);C->RegisterComponent();return C;};
	Segs=Ism(TEXT("SM_CP_Seg"),NSeg-1,true);Legs=Ism(TEXT("SM_CP_Leg"),(NSeg-2)*2,false);Ends=Ism(TEXT("SM_CP_LegEnd"),2,false);Head=Mk(TEXT("SM_CP_Head"),true);Feelers.Add(Mk(TEXT("SM_CP_Antenna"),false));Feelers.Add(Mk(TEXT("SM_CP_Antenna"),false));Crack=Mk(TEXT("SM_CP_Crack"),false);
	Drop=Mk(TEXT("SM_CP_Antenna"),false);Drop->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere")));Drop->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Jelly/M_Water.M_Water")));Drop->SetVisibility(false);
	Relocate(GetActorLocation(),GetActorRotation().Yaw);
}
float AFoeCentipede::Length()const{return Gap*(NSeg-1)+30;}
float AFoeCentipede::WetAt(const FVector&A)const{auto*W=AWet::Get(GetWorld());return W?W->At(A+FVector(0,0,4)):0;}
void AFoeCentipede::Push(const FVector&A,const FVector&Up,bool bUnder)
{
	const float S=Path.Num()?Path.Last().S+FVector::Dist(Path.Last().P,A):0;Path.Add({A,Up,S,bUnder});
	while(Path.Num()>3&&S-Path[1].S>Length()+90)Path.RemoveAt(0,1,EAllowShrinking::No);
}
void AFoeCentipede::Relocate(const FVector&At,float InYaw)
{
	FVector G=At;FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(CentGround),false,this);if(auto*J=Jel(this))Q.AddIgnoredActor(J);if(GetWorld()->SweepSingleByChannel(H,At+FVector(0,0,120),At-FVector(0,0,1500),FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(14),Q))G=FVector(At.X,At.Y,H.ImpactPoint.Z);
	HomeAt=G;Hp=G;Hn=FVector::UpVector;Hf=FRotator(0,InYaw,0).Vector();Spot=G;Path.Reset();Crumbs.Reset();Log.Reset();Want=-1;Vel=FVector::ZeroVector;Curled=Reared=Lunge=0;Frost=0;Cool=0;for(int i=0;i<NSeg;i++){Roll[i]=RollV[i]=0;}
	Crack->SetWorldTransform(FTransform(FRotator(0,InYaw,0),G+FVector(0,0,.2f),FVector(CK)));
	// it starts below the crack, so that it comes out head first
	for(int i=40;i>=0;i--)Push(G-FVector(0,0,i*12.f),-Hf,true);
	End(this,false);St=Rest;StT=0;RestT=3;
}
void AFoeCentipede::Lay(){Path.Reset();for(int i=50;i>=0;i--)Push(HomeAt-Hf*(i*10.f),FVector::UpVector,false);Hp=HomeAt;Hn=FVector::UpVector;St=Groom;StT=1.3f;bPaused=true;}
void AFoeCentipede::Emerge(){if(!Path.Num()||!Path.Last().Under)return;Hp=HomeAt;Hn=FVector::UpVector;Push(Hp,Hn,false);}
void AFoeCentipede::To(ECe Next)
{
	if(St==Next)return;UE_LOG(LogUG,Display,TEXT("centipede %d>%d after %.2fs at %s"),(int)St,(int)Next,StT,*Hp.ToCompactString());St=Next;StT=0;StateMask|=1<<(int)Next;Drop->SetVisibility(false);
	if(Next==Rest)RestT=RR(5,9);
	if(Next==Rear||Next==Strike)UGSound(this,"centipede_hiss",Hp,Next==Strike?1.f:.7f);if(Next==Flinch||Next==Curl)UGSound(this,"woodlouse_flip",Hp,.9f,.7f);
}
void AFoeCentipede::Done(bool bHarmed){End(this,bHarmed);bAttacking=false;Cool=bHarmed?6.f:2.5f;}
// Crawl over whatever is there: into a wall means up it, off an edge means round it.
void AFoeCentipede::Crawl(const FVector&Dir,float Speed,float Dt)
{
	if(Speed<=0){Vel=FVector::ZeroVector;return;}
	FVector D=FVector::VectorPlaneProject(Dir,Hn).GetSafeNormal();if(D.IsNearlyZero())D=Hf;
	// turn, not snap
	const float Turn=FMath::Acos(FMath::Clamp((float)FVector::DotProduct(Hf,D),-1.f,1.f));const float Max=7.5f*Dt;
	if(Turn>.001f){FVector Ax=FVector::CrossProduct(Hf,D).GetSafeNormal();if(Ax.IsNearlyZero())Ax=Hn;Hf=FQuat(Ax,FMath::Min(Turn,Max)).RotateVector(Hf);}
	Hf=FVector::VectorPlaneProject(Hf,Hn).GetSafeNormal();
	float Left=Speed*Dt*(Turn>1.6f?.35f:1.f);FCollisionQueryParams Q(SCENE_QUERY_STAT(Cent),false,this);if(auto*J=Jel(this))Q.AddIgnoredActor(J);const FVector Old=Hp;
	while(Left>.01f)
	{
		const float s=FMath::Min(Left,5.f);Left-=s;FHitResult H;
		auto Good=[&](const FHitResult&R){auto*C=R.GetComponent();return !R.bStartPenetrating&&!(C&&C->IsSimulatingPhysics()&&C->GetMass()<60);};
		// ahead: something to climb?
		if(GetWorld()->SweepSingleByChannel(H,Hp+Hn*11,Hp+Hn*11+Hf*(s+17),FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(6),Q)&&Good(H))
		{
			const FVector Wn=H.ImpactNormal;const FVector Upw=FVector::VectorPlaneProject(Hn,Wn).GetSafeNormal();
			if(WetAt(H.ImpactPoint)<.4f){Hn=(Hn+Wn*1.2f).GetSafeNormal();if(FVector::DotProduct(Hn,Wn)>.85f||H.Distance<3){Hn=Wn;Hf=Upw.IsNearlyZero()?Hf:Upw;Hp=H.ImpactPoint;Push(Hp,Hn);continue;}}
		}
		const FVector Nx=Hp+Hf*s;
		if(WetAt(Nx+Hf*20)>.45f){Hf=FQuat(Hn,2.2f*Dt*6).RotateVector(Hf);break;}
		// a fat probe, so that it bridges the grout between tiles and boards instead of diving into it
		if(GetWorld()->SweepSingleByChannel(H,Nx+Hn*19,Nx-Hn*11,FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(10),Q)&&Good(H)){Hp=H.Location-Hn*10;Hn=FMath::VInterpNormalRotationTo(Hn,H.ImpactNormal,1,s*4.f);}
		else if([&]{for(float f:{14.f,26.f,44.f}){FHitResult Hk;if(GetWorld()->LineTraceSingleByChannel(Hk,Nx+Hf*f+Hn*13,Nx+Hf*f-Hn*30,ECC_GameTraceChannel1,Q)&&Good(Hk))return true;}return false;}()){Hp=Nx;}
		else if(GetWorld()->LineTraceSingleByChannel(H,Nx-Hn*14+Hf*2,Nx-Hn*14-Hf*24,ECC_GameTraceChannel1,Q)&&Good(H))
		{	// over the edge and down the face of it
			const FVector Wn=H.ImpactNormal;const FVector Dn=FVector::VectorPlaneProject(-Hn,Wn).GetSafeNormal();Hn=Wn;Hf=Dn.IsNearlyZero()?-Hn:Dn;Hp=H.ImpactPoint;
		}
		else if(GetWorld()->LineTraceSingleByChannel(H,Nx+FVector(0,0,8),Nx-FVector(0,0,900),ECC_GameTraceChannel1,Q)&&Good(H)){Hp=FVector(Nx.X,Nx.Y,FMath::Max(H.ImpactPoint.Z,Hp.Z-700*Dt));Hn=FMath::VInterpNormalRotationTo(Hn,FVector::UpVector,1,s*6);}
		else{Hf=-Hf;break;}
		Hf=FVector::VectorPlaneProject(Hf,Hn).GetSafeNormal();if(Hf.IsNearlyZero())Hf=FVector::VectorPlaneProject(FVector::ForwardVector,Hn).GetSafeNormal();
		if(!Path.Num()||FVector::Dist(Path.Last().P,Hp)>=3)Push(Hp,Hn);
	}
	Vel=(Hp-Old)/FMath::Max(Dt,.001f);Dist+=FVector::Dist(Hp,Old);if(St==Follow)Followed+=FVector::Dist(Hp,Old);
}
// Reverse out along its own track: it can never clip anything it did not already pass.
void AFoeCentipede::Back(float Speed,float Dt)
{
	float Left=Speed*Dt;const FVector Old=Hp;
	while(Left>0&&Path.Num()>12&&!Path[Path.Num()-2].Under){const float d=FVector::Dist(Path.Last().P,Path[Path.Num()-2].P);if(d>Left)break;Left-=d;Path.Pop(EAllowShrinking::No);
		// grow the tail backwards so the body keeps its length
		const FVector Dir=(Path[0].P-Path[1].P).GetSafeNormal();FPt A=Path[0];A.P+=Dir*d;A.S=Path[0].S-d;Path.Insert(A,0);}
	if(Path.Num()){Hp=Path.Last().P;Hn=Path.Last().N;}
	Vel=(Hp-Old)/FMath::Max(Dt,.001f);Dist-=FVector::Dist(Hp,Old);
}
void AFoeCentipede::Sample(float B,FVector&A,FVector&Up,FVector&Fwd,bool&bUnder)const
{
	const float Want_=Path.Last().S-B;int lo=0,hi=Path.Num()-1;while(hi-lo>1){const int m=(lo+hi)/2;if(Path[m].S<=Want_)lo=m;else hi=m;}
	const FPt&a=Path[lo],&b=Path[hi];const float f=FMath::Clamp((Want_-a.S)/FMath::Max(.01f,b.S-a.S),0.f,1.f);A=FMath::Lerp(a.P,b.P,f);Up=FMath::Lerp(a.N,b.N,f).GetSafeNormal();Fwd=(b.P-a.P).GetSafeNormal();bUnder=a.Under&&b.Under;
}
void AFoeCentipede::Smell(float Dt,AJelly*J)
{
	CrumbT+=Dt;const float Rj=50*J->Size,Now=GetWorld()->GetTimeSeconds();
	if(J->Body.Touching>0)
	{
		const FVector A=J->Com()-J->Up()*(Rj*.82f);
		if(!Crumbs.Num()||FVector::Dist(Crumbs.Last().P,A)>34){if(WetAt(A)<.4f){if(Crumbs.Num()&&FVector::Dist(Crumbs.Last().P,A)>600)Serial+=8;/* a leap: the taste stops */Crumbs.Add({A,Now,Serial++});Log.Add(A);if(Log.Num()>600)Log.RemoveAt(0,100);}else Serial+=8;}
	}
	if(CrumbT>.25f){CrumbT=0;Crumbs.RemoveAll([&](const FCrumb&c){return Now-c.T>40||WetAt(c.P)>.4f;});}
}
void AFoeCentipede::Bite(AJelly*J)
{
	Bites++;const float Got=Take(J,J->SizeGoal*.15f);UE_LOG(LogUG,Display,TEXT("centipede bites %.3f"),Got);
	J->Hurt(Hp,380);UGSound(this,"hurt",Hp,1);UGSound(this,"grab_1",Hp,1,.8f);
	if(Got>.02f){if(auto*B=GetWorld()->SpawnActor<AFoeBit>(J->Com()+FVector(0,0,30*J->Size),FRotator::ZeroRotator))B->Fill(Got,(J->Com()-Hp).GetSafeNormal2D()*RR(220,330)+FVector(RR(-90,90),RR(-90,90),280));}
	if(auto*S=AStory::Get(GetWorld()))S->Note("centi",TEXT("Hey, that centipede's got a bit of me! I can roll over it to get it back."));
}
void AFoeCentipede::Struck(const FVector&At,const FVector&V,float S,bool bFrost)
{
	auto*J=Jel(this);if(!J||HitCool>0||St==Gone||St==Pinned)return;HitCool=.4f;
	int Near_=0;float Best=1e9;for(int i=0;i<NSeg;i++){const float d=FVector::DistSquared(SegAt[i],At);if(d<Best){Best=d;Near_=i;}}
	const float Big=FMath::Clamp(J->Size,.6f,4.f),Ram=480/FMath::Sqrt(Big);UE_LOG(LogUG,Display,TEXT("centipede struck seg %d speed %.0f"),Near_,S);
	if(bFrost||J->Essence==EEssence::Frost){Frost=4.5f;Done(false);To(Frozen);return;}
	if(S>Ram)
	{	// knocked over: the hit segment rolls hardest, its neighbours follow
		const float sg=FVector::DotProduct(V,FVector::CrossProduct(Hn,Hf))>0?1.f:-1.f;for(int i=0;i<NSeg;i++){const float w=FMath::Exp(-FMath::Square((i-Near_)/4.f));RollV[i]+=sg*w*FMath::Min(S,1100.f)*.022f;}
		if(Near_>3&&Near_<17){Whips++;Done(false);To(Whip);}else{Done(false);To(Probe);}
		UGSound(this,"woodlouse_flip",At,.9f,1.3f);return;
	}
	if(S>40&&Near_>3&&Near_<17&&S>200){Whips++;Done(false);To(Whip);return;}
	if(S>25&&(St==Rest||St==Patrol||St==Drink||St==Groom||St==Follow||St==Search)){Done(false);To(Probe);}
}
void AFoeCentipede::Load(const FVector&At,const FVector&I,float Dt){}
FVector AFoeCentipede::SurfaceVelocity(const FVector&A)const{return Vel;}
void AFoeCentipede::Think(float Dt,AJelly*J)
{
	const FVector Jc=J->Com();const float Js=J->Size,Rj=50*Js,Dj=FVector::Dist(Jc,Hp);const bool Hidden=Calm(this);
	const float Slow=Frost>0?.3f:1.f;Frost-=Dt;Cool-=Dt;VibeCool-=Dt;SunCool-=Dt;
	const FVector ToJ=Jc-Hp;const bool Hunting=St==Follow||St==Search||St==Rear||St==Probe;
	const bool Active=St!=Curl&&St!=Flinch&&St!=Gone&&St!=Pinned&&St!=Frozen;
	// light and vibration
	if(Active&&J->Essence==EEssence::Glow&&Dj<330+Rj&&St!=Retreat){Flinches++;Done(false);To(Flinch);}
	if(Active){SunT-=Dt;if(SunT<=0){SunT=.15f;if(SunOn(GetWorld(),Hp+Hn*16)){if(Shade>1.2f&&SunCool<=0){SunCool=8;Flinches++;Done(false);To(Flinch);}Shade=0;}else Shade+=.15f;}}
	// big enough to pin it
	if(Js>=3.5f&&St!=Gone&&St!=Pinned){int Under_=0;for(int i=0;i<NSeg;i+=2)if(!Under[i]&&FVector::Dist(SegAt[i],Jc)<Rj+16)Under_++;if(Under_>=2&&J->Body.Touching>0){PinT+=Dt;if(PinT>.35f){Done(false);To(Pinned);}}else PinT=0;if(St!=Flee&&St!=Pinned&&Dj<800+Rj){Done(false);To(Flee);}}
	float Speed=0;FVector Dir=Hf;const float Wig=FMath::Sin(Dist*.045f)*.22f;
	auto Go=[&](const FVector&A,float V){Dir=(A-Hp).GetSafeNormal();Speed=V;};
	// a fresh trail underfoot, or you, close enough to smell
	auto Scent=[&](int After,float R)->int{for(const auto&c:Crumbs)if(c.Id>After&&FVector::Dist(c.P,Hp)<R)return c.Id;return -1;};
	const bool Hungry=!Hidden&&Cool<=0&&Js>.75f&&Js<3.5f;
	const bool Idle=St==Rest||St==Patrol||St==Drink||St==Groom;
	if(Idle&&Hungry){const int Id=Scent(-1,170);if(Id>=0||Dj<230+Rj){Want=Id;Emerge();To(Follow);}}
	// always hungry: anything small that comes within reach of the claws is dinner
	EatT-=Dt;if(EatT<=0&&Active&&St!=Eat&&St!=Strike&&St!=Flee){EatT=.12f;TArray<FOverlapResult> Ov;FCollisionQueryParams Q(SCENE_QUERY_STAT(CentEat),false,this);Q.AddIgnoredActor(J);FCollisionObjectQueryParams O;O.AddObjectTypesToQuery(ECC_PhysicsBody);if(GetWorld()->OverlapMultiByObjectType(Ov,Hp+Hf*18+Hn*10,FQuat::Identity,O,FCollisionShape::MakeSphere(34),Q))for(auto&R:Ov){auto*C=R.GetComponent();if(!C||!C->IsSimulatingPhysics()||C->GetMass()>30||Cast<AFoeBit>(C->GetOwner())||C->GetPhysicsLinearVelocity().Size()<60)continue;Meal=C;C->SetSimulatePhysics(false);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);Meals++;Done(false);Emerge();To(Eat);UGSound(this,"grab_3",Hp,.7f,.7f);break;}}
	switch(St){
	case Eat:
		Cool=FMath::Max(Cool,12.f);if(auto*C=Meal.Get())C->SetWorldLocation(Hp+Hf*(20+3*FMath::Sin(StT*13))+Hn*(8+2*FMath::Sin(StT*17)));
		if(StT>6){if(auto*C=Meal.Get()){C->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);C->SetSimulatePhysics(true);C->SetPhysicsLinearVelocity(-Hf*120+Hn*160);}Meal=nullptr;To(Home_);}break;
	case Rest:
		ActMask|=1;if(StT>RestT){const int Pick=Picks++;if(Pick%3==0){Emerge();Spot=HomeAt+FVector(RR(-1,1),RR(-1,1),0).GetSafeNormal()*RR(170,300);To(Patrol);}else if(Pick%3==1){Emerge();Spot=HomeAt+FVector(RR(-1,1),RR(-1,1),0).GetSafeNormal()*190;To(Drink);}else{Emerge();To(Groom);}}
		break;
	case Patrol:
		ActMask|=2;Go(Spot,170);Dir=Dir.RotateAngleAxis(Wig*40,Hn);if(FVector::Dist2D(Hp,Spot)<45){Spot=HomeAt+FVector(RR(-1,1),RR(-1,1),0).GetSafeNormal()*RR(150,330);}
		if(StT>9){Spot=HomeAt;To(Home_);}break;
	case Drink:
		ActMask|=4;Drop->SetVisibility(true);if(FVector::Dist2D(Hp,Spot)>40&&StT<5){Go(Spot,170);Drop->SetWorldLocation(Spot+FVector(0,0,4));Drop->SetWorldScale3D(FVector(.13f,.13f,.1f));}
		else{const float f=FMath::Max(.15f,1-(StT-2)/6);Drop->SetWorldScale3D(FVector(.13f,.13f,.1f)*f);Drop->SetWorldLocation(Hp+Hf*26+Hn*3);}
		if(StT>9)To(Home_);break;
	case Groom:
		ActMask|=8;if(StT<1.2f)Go(Hp+Hf*100,90);if(StT>8)To(Home_);break;
	case Home_:
		Go(HomeAt,200);if(FVector::Dist2D(Hp,HomeAt)<30||StT>8){Relocate(HomeAt,Hf.Rotation().Yaw);To(Rest);}break;
	case Follow:
	{
		if(Hidden||Js>=3.5f){Done(false);To(Home_);break;}
		if(FVector::Dist(Hp,Jc)<300+Rj&&FMath::Abs(ToJ.Z)<200+Rj){Go(Jc-FVector(0,0,Rj*.6f),Dj<230+Rj?450:400);
			if(Dj<70+Rj&&Cool<=0&&May(this)){Begin(this);bAttacking=true;To(Rear);}
			else if(Dj<70+Rj)Speed=0;
			Want=Crumbs.Num()?Crumbs.Last().Id:Want;break;}
		int32 Ci=Crumbs.IndexOfByPredicate([&](const FCrumb&c){return c.Id>=Want;});
		if(Ci==INDEX_NONE||(Crumbs[Ci].Id>Want+6&&FVector::Dist(Crumbs[Ci].P,Hp)>150)){Lost++;SearchA=0;Spot=Hp;To(Search);break;}
		// it turns on a 52 radius: a crumb close by or just behind is already tasted, or it would circle it for ever
		auto Passed=[&](const FVector&P){const float d=FVector::Dist(P,Hp);return FVector::Dist2D(Hp,P)<30||(FMath::Abs(P.Z-Hp.Z)<60&&(d<70||(d<110&&FVector::DotProduct(P-Hp,Hf)<0)));};
		while(Ci+1<Crumbs.Num()&&Crumbs[Ci+1].Id<=Crumbs[Ci].Id+6&&Passed(Crumbs[Ci].P))Ci++;
		Want=Passed(Crumbs[Ci].P)?Crumbs[Ci].Id+1:Crumbs[Ci].Id;
		Go(Crumbs[Ci].P,390);
		// keep the mean honest: how far off the laid trail is the head
		{float Best=1e9;for(int i=1;i<Log.Num();i++)Best=FMath::Min(Best,(float)FVector::DistSquared(FMath::ClosestPointOnSegment(Hp,Log[i-1],Log[i]),Hp));if(Best<1e8){ErrSum+=FMath::Sqrt(Best);ErrN++;}}
		break;
	}
	case Search:
	{	// casting about where the taste ran out
		SearchA+=Dt*3.6f;Dir=Hf.RotateAngleAxis(FMath::Sin(SearchA)*70,Hn);Speed=StT<1.1f?0:110;FeelA=1;
		if(StT>1.1f){const int Id=Scent(Want+2,120);if(Id>=0){Want=Id;To(Follow);break;}}
		if(Dj<260+Rj&&Hungry){Want=Crumbs.Num()?Crumbs.Last().Id:0;To(Follow);break;}
		if(StT>4.5f){Crumbs.Reset();Done(false);To(Home_);}break;
	}
	case Rear:
	{	// the tell: front up, claws apart, for a long beat
		Dir=ToJ.GetSafeNormal2D();Speed=0;const FVector F=FVector::VectorPlaneProject(ToJ,Hn).GetSafeNormal();if(!F.IsNearlyZero())Hf=FMath::VInterpNormalRotationTo(Hf,F,Dt,200);
		J->LookAt=Hp+Hn*30;J->LookAtWeight=FMath::Min(1.f,StT*4);
		if(StT>.8f){MinTell=FMath::Min(MinTell,StT);To(Strike);}break;
	}
	case Strike:
		if(StT<.16f){Go(Jc,520);if(Dj<52+Rj&&Jc.Z-Hp.Z<Rj*2+40){Bite(J);Done(true);To(Retreat);}}
		else if(StT>.5f){Done(false);To(Probe);}break;
	case Flinch:
		if(StT<1.3f)Back(260,Dt);else if(StT>2){Want=Serial;To(Retreat);}break;
	case Retreat:
		Go(HomeAt,330);if(St==Retreat&&StT>3){To(Home_);}break;
	case Curl:
		if(StT>3.6f){Done(false);To(Probe);}break;
	case Whip:
		J->LookAt=Hp;J->LookAtWeight=1;
		if(StT>1.1f){if(Hungry&&May(this)&&Dj<150+Rj){Begin(this);bAttacking=true;To(Rear);}else To(Retreat);}break;
	case Probe:
	{	// stops, turns to you, feels the air
		FeelA=1;const FVector F=FVector::VectorPlaneProject(ToJ,Hn).GetSafeNormal();if(!F.IsNearlyZero())Hf=FMath::VInterpNormalRotationTo(Hf,F,Dt,140);
		if(StT>1.4f){const bool Trail=Crumbs.Num()&&Crumbs.Last().Id>=Want&&!Hidden&&Js>.75f&&Js<3.5f;if(Hungry&&Dj<400+Rj){Want=Crumbs.Num()?Crumbs.Last().Id:0;To(Follow);}else if(Trail)To(Follow);else To(Home_);}break;
	}
	case Frozen:
		Speed=0;if(StT>1.6f){Done(false);To(Retreat);}break;
	case Flee:
		Dir=(Hp-Jc).GetSafeNormal2D();if(FVector::Dist2D(Hp,HomeAt)<500||StT>2)Dir=(HomeAt-Hp).GetSafeNormal2D();Speed=470;if(FVector::Dist2D(Hp,HomeAt)<35){To(Gone);}break;
	case Pinned:
		if(StT>1.4f){Dir=(HomeAt-Hp).GetSafeNormal2D();Speed=500;if(FVector::Dist2D(Hp,HomeAt)<35||StT>6)To(Gone);}break;
	case Gone:
		if(StT<1.2f){Push(Hp-FVector(0,0,520*Dt),-Hf,true);Hp=Path.Last().P;}break;
	default:break;
	}
	if(Speed>0&&St!=Gone)Crawl(Dir,FMath::Min(520.f,Speed*Slow),Dt);else if(St!=Flinch)Vel=FVector::ZeroVector;
}
void AFoeCentipede::Pose(float Dt,AJelly*J)
{
	const float Js=J->Size;const FVector Jc=J->Com();
	Curled=Ease(Curled,St==Curl?1.f:(St==Rest&&Path.Num()&&!Path.Last().Under?.85f:0.f),Dt,7);
	Reared=Ease(Reared,St==Rear||St==Whip||(St==Search&&StT<.8f)?1.f:(St==Flinch?.55f:(St==Pinned&&StT<1.4f?.4f:0.f)),Dt,9);
	TArray<FTransform> Tb,Tl,Te;Tb.Reserve(NSeg-1);Tl.Reserve((NSeg-2)*2);
	const FTransform Hid(FQuat::Identity,FVector(0,0,-90000),FVector(.0001f));
	FVector Cc=Hp,Cu=Hn;if(Curled>.01f){FVector a,b,c;bool u;Sample(Gap*6,a,b,c,u);Cc=a;Cu=b;}
	const FVector Cx=FVector::VectorPlaneProject(Hf,Cu).GetSafeNormal(),Cy=FVector::CrossProduct(Cu,Cx);
	const bool Thrash=St==Pinned&&StT<1.4f;
	for(int i=0;i<NSeg;i++)
	{
		FVector A,Up,F;bool Un_;Sample(i*Gap+(i?6:0),A,Up,F,Un_);if(F.IsNearlyZero())F=Hf;
		Under[i]=Un_||(St==Gone&&StT>1.2f);
		if(Curled>.01f&&!Un_){const float th=1.1f+FMath::Sqrt(i+1.f)*1.9f,r=10+i*2.6f;const FVector On=Cc+(Cx*FMath::Cos(-th)+Cy*FMath::Sin(-th))*r+Cu*(i<2?7.f:0.f),Tg=(Cx*FMath::Sin(-th)-Cy*FMath::Cos(-th)).GetSafeNormal();A=FMath::Lerp(A,On,Curled);Up=FMath::Lerp(Up,Cu,Curled).GetSafeNormal();F=FMath::Lerp(F,Tg,Curled).GetSafeNormal();}
		// front raised: a curve up from the fifth segment
		if(Reared>.01f&&i<6){const float w=(6-i)/6.f;A+=Up*(w*w*78*Reared)-F*(w*30*Reared);const FVector Pitched=(F+Up*(w*1.2f*Reared)).GetSafeNormal();F=Pitched;if(St==Whip){const FVector Tj=FVector::VectorPlaneProject(Jc-A,Up).GetSafeNormal();const float sw=FMath::Sin(StT*13)*w*34;A+=FVector::CrossProduct(Up,F)*sw+Tj*(w*18);F=FMath::Lerp(F,Tj,w*.7f).GetSafeNormal();}}
		if(St==Search&&StT>.7f&&StT<1.05f&&i<5)A+=Hf*((5-i)/5.f*30*FMath::Sin((StT-.7f)/.35f*UE_PI));
		if(St==Strike&&i<5)A+=Hf*((5-i)/5.f*34*FMath::Sin(FMath::Min(1.f,StT/.32f)*UE_PI));
		// hit rolls, each a damped spring
		RollV[i]+=(-Roll[i]*70-RollV[i]*5.5f)*Dt;if(i){RollV[i]+=(Roll[i-1]-Roll[i])*30*Dt;}Roll[i]=FMath::Clamp(Roll[i]+RollV[i]*Dt,-3.f,3.f);
		float Rl=Roll[i];if(Thrash)Rl+=FMath::Sin(StT*24-i*.9f)*.9f;
		const float Shiv=Frost>0?FMath::Sin(StT*55+i*2)*.05f:0;
		const float Lift_=1.6f+FMath::Sin(Dist*.09f-i*.9f)*.6f+FMath::Abs(FMath::Sin(Rl))*11;
		const FQuat Qs=FQuat(F,Rl+Shiv)*FRotationMatrix::MakeFromXZ(F,Up).ToQuat();
		const FVector Loc=A+Up*Lift_;SegAt[i]=Loc+Up*9;SegN[i]=Up;
		const float Taper=i<14?1.f:1.f-(i-14)*.045f;const FVector Scl=Under[i]?FVector(.0001f):FVector(CK*(i==NSeg-1?.9f:1),CK*Taper,CK*Taper);
		if(i==0){FQuat Hq=Qs;if(St==Eat)Hq=Qs*FRotator(-6+8*FMath::Sin(StT*13),0,0).Quaternion();if(St==Search&&StT>1.1f)Hq=Qs*FRotator(10,32*FMath::Sin(StT*2.4f),18*FMath::Sin(StT*1.6f)).Quaternion();if(St==Drink&&StT>2)Hq=Qs*FRotator(-16+5*FMath::Sin(StT*9),0,0).Quaternion();if(St==Groom)Hq=Qs*FRotator(-8,26*FMath::Sin(StT*1.9f),10*FMath::Sin(StT*3.8f)).Quaternion();if(Reared>.1f)Hq=Qs*FRotator(Reared*18,0,0).Quaternion();
			Head->SetWorldTransform(Under[0]?Hid:FTransform(Hq,Loc,FVector(CK*(1+.04f*Reared))));
			for(int s=0;s<2;s++){const float sg=s?1.f:-1.f;float Yw=sg*(FeelA*14*FMath::Sin(StT*7+s*2.4f)+7*FMath::Sin(Dist*.03f+StT*2+s*3)),Pt_=9*FMath::Sin(StT*3.3f+s*1.7f)+FeelA*8*FMath::Sin(StT*11+s);
				if(St==Groom){const float w=FMath::Fmod(StT*.5f+s*.5f,1.f);Yw=sg*FMath::Lerp(-38.f,8.f,w);Pt_=-22*FMath::Sin(w*UE_PI);}if(Reared>.1f){Yw+=sg*18*Reared;Pt_+=14*Reared;}if(St==Curl){Yw=sg*34;Pt_=-10;}
				const FQuat Fq=Hq*FRotator(Pt_,sg*Yw*.5f+(St==Groom?sg*Yw:0),0).Quaternion();const FVector Base=Loc+Hq.RotateVector(FVector(.82f,sg*.5f,.75f)*Un);
				Feelers[s]->SetWorldTransform(Under[0]?Hid:FTransform(Fq,Base,FVector(CK,CK*sg,CK)));}
		}
		else Tb.Add(FTransform(Qs,Loc,Scl));
		if(i>=1)
		{
			const bool Last=i==NSeg-1;
			for(int s=0;s<2;s++)
			{
				const float sg=s?1.f:-1.f;float Ph=FMath::Frac(Dist/52-i*.13f+s*.5f);if(Ph<0)Ph+=1;float Sw,Lf=0;const float Du=.6f,Am=.5f;
				if(Ph<Du)Sw=FMath::Lerp(-Am,Am,Ph/Du);else{const float f=(Ph-Du)/(1-Du);Sw=FMath::Lerp(Am,-Am,FMath::SmoothStep(0.f,1.f,f));Lf=FMath::Sin(f*UE_PI)*.45f;}
				if(St==Curl){Sw*=.25f;Lf=-.45f;}if(Thrash||FMath::Abs(Rl)>.5f){Sw=FMath::Sin(StT*31+i*1.3f+s*2)*.6f;Lf=FMath::Sin(StT*23+i*2.1f)*.5f;}if(Reared>.3f&&i<6){Sw=-.4f+.3f*FMath::Sin(StT*12+i+s*2);Lf=.35f*Reared;}
				const FQuat Lq=Qs*FQuat(FVector::UpVector,sg>0?Sw:UE_PI-Sw)*FQuat(FVector::ForwardVector,Lf);
				const FVector Hip=Loc+Qs.RotateVector(FVector(0,sg*.72f*Taper,.45f)*Un);
				if(Last){const float w=.16f*FMath::Sin(StT*2.7f+s*2)+Sw*.25f;Te.Add(FTransform(Qs*FRotator(0,sg*-90-sg*42+FMath::RadiansToDegrees(w)*0,0).Quaternion()*FQuat(FVector::UpVector,w),Hip,Under[i]?FVector(.0001f):FVector(CK*.95f)));}
				else Tl.Add(Under[i]?Hid:FTransform(Lq,Hip,FVector(CK*Taper*(i>15?1.1f:1.f))));
			}
		}
	}
	FeelA=Ease(FeelA,0,Dt,1);
	Segs->BatchUpdateInstancesTransforms(0,Tb,true,true,true);Legs->BatchUpdateInstancesTransforms(0,Tl,true,true,true);Ends->BatchUpdateInstancesTransforms(0,Te,true,true,true);
}
void AFoeCentipede::Tick(float Dt)
{
	Super::Tick(Dt);Dt=FMath::Min(Dt,.033f);auto*J=Jel(this);if(!J||Path.Num()<2)return;const float Dj=FVector::Dist(J->Com(),Hp);
	if(Dj>3500+50*J->Size&&(St==Rest||St==Gone)&&StT>2)return;
	FCost Cost;StT+=Dt;HitCool-=Dt;J->LookAtWeight=FMath::Max(0.f,J->LookAtWeight-Dt*3);
	if(!bBound){bBound=true;J->OnEvent.AddWeakLambda(this,[this](const FJellyEvent&E){if(E.Kind!=FJellyEvent::Splat||St==Gone||St==Pinned||St==Curl||VibeCool>0)return;if(E.Power<520)return;float Best=1e9;for(int i=0;i<NSeg;i+=2)if(!Under[i])Best=FMath::Min(Best,(float)FVector::Dist(SegAt[i],E.P));if(Best<120+E.Power*.35f){VibeCool=7;Curls++;Done(false);To(Curl);}});}
	const FVector HeadWas=Hp;Smell(Dt,J);if(!bPaused)Think(Dt,J);Pose(Dt,J);
	{const float Run=FVector::Dist(Hp,HeadWas)/FMath::Max(.001f,Dt);if(Run>25&&Run<3000)UGVoiceLoop(this,TEXT("centipede_run_loop"),GetUniqueID(),Hp,FMath::Clamp(Run/300.f,.25f,1.f),FMath::Clamp(Run/220.f,.5f,1.8f),60);}
	// does any of it sit inside something solid?
	OverT-=Dt;if(OverT<=0&&St!=Curl){OverT=.2f;for(int i=0;i<NSeg;i+=1){if(Under[i]||FMath::Abs(Roll[i])>.3f||FVector::Dist2D(SegAt[i],HomeAt)<55)continue;Samples++;if(Solid(GetWorld(),SegAt[i],4.5f,this)){Overlaps++;if(Overlaps<12)UE_LOG(LogUG,Display,TEXT("centipede overlap seg %d at %s"),i,*SegAt[i].ToCompactString());}}}
}

// ================================================================ script words and readings for the bot
namespace
{
	template<class T>T*First(const UWorld*W){for(TActorIterator<T>It(W);It;++It)return *It;return nullptr;}
	// the spider the test is about: the one nearest the jelly, chosen once by the word that places her
	TWeakObjectPtr<AFoeSpider> Sub_;
	AFoeSpider*Spi(const UWorld*W){if(Sub_.IsValid()&&Sub_->GetWorld()==W)return Sub_.Get();return First<AFoeSpider>(W);}
	double A(const TArray<FString>&V,int i,double d=0){return V.IsValidIndex(i)?FCString::Atod(*V[i]):d;}
	FBotWord WArm(TEXT("foes_arm"),[](UWorld*W,const TArray<FString>&V){Foe::Fresh(W);Foe::Gov.Armed=A(V,0,1)>0;Foe::Gov.Until=0;Foe::Gov.Holder=nullptr;});
	FBotWord WSpider(TEXT("foes_spider"),[](UWorld*W,const TArray<FString>&V){if(auto*S=Spi(W)){Sub_=S;S->Relocate(FVector(A(V,0),A(V,1),A(V,2)),A(V,3));Foe::Gov.Until=0;Foe::Gov.Holder=nullptr;}});
	FBotWord WAct(TEXT("foes_act"),[](UWorld*W,const TArray<FString>&V){if(auto*S=Spi(W))S->SetAct((int)A(V,0),A(V,1,30));});
	FBotWord WCent(TEXT("foes_cent"),[](UWorld*W,const TArray<FString>&V){if(auto*C=First<AFoeCentipede>(W)){C->Relocate(FVector(A(V,0),A(V,1),A(V,2)),A(V,3));Foe::Gov.Until=0;Foe::Gov.Holder=nullptr;}});
	FBotWord WLay(TEXT("foes_lay"),[](UWorld*W,const TArray<FString>&V){if(auto*C=First<AFoeCentipede>(W))C->Lay();});
	FBotWord WCs(TEXT("foes_cstate"),[](UWorld*W,const TArray<FString>&V){if(auto*C=First<AFoeCentipede>(W))C->SetState((int)A(V,0));});
	FBotWord WHold(TEXT("foes_hold"),[](UWorld*W,const TArray<FString>&V){if(auto*C=First<AFoeCentipede>(W))C->bPaused=A(V,0)>0;});
	FBotWord WWater(TEXT("foes_water"),[](UWorld*W,const TArray<FString>&V){if(auto*Wt=AWet::Get(W))for(int i=0;i<3;i++)Wt->Add(FVector(A(V,0),A(V,1),A(V,2)),A(V,3,200),1.f);});
	FBotWord WSoft(TEXT("foes_soft"),[](UWorld*W,const TArray<FString>&V){CVarSoft->Set((int)A(V,0,1),ECVF_SetByCode);});
#define SR(Name,Expr) FBotRead R_##Name(TEXT(#Name),[](const UWorld*W)->double{auto*S=Spi(W);return S?(double)(Expr):-1;});
#define CR(Name,Expr) FBotRead R_##Name(TEXT(#Name),[](const UWorld*W)->double{auto*C=First<AFoeCentipede>(W);return C?(double)(Expr):-1;});
	SR(spider_state,S->St) SR(spider_crouching,S->St==AFoeSpider::Crouch) SR(spider_pounces,S->Pounces) SR(spider_hits,S->Hits) SR(spider_misses,S->Misses) SR(spider_ends,S->Hits+S->Misses) SR(spider_offs,S->Offs) SR(spider_offmask,S->OffMask) SR(spider_tumbles,S->Tumbles) SR(spider_shadows,S->Shadows) SR(spider_overlaps,S->Overlaps) SR(spider_states,S->StateMask) SR(spider_acts,S->ActMask) SR(spider_watchmove,S->WatchMoved) SR(spider_tell,S->MinTell)
	SR(spider_dist,Foe::Jel(S)?FVector::Dist(S->GetActorLocation(),Foe::Jel(S)->Com()):0) SR(spider_up,S->GetActorUpVector().Z) SR(spider_x,S->GetActorLocation().X) SR(spider_y,S->GetActorLocation().Y) SR(spider_z,S->GetActorLocation().Z)
	CR(cent_state,C->St) CR(cent_bites,C->Bites) CR(cent_flinch,C->Flinches) CR(cent_curls,C->Curls) CR(cent_whips,C->Whips) CR(cent_lost,C->Lost) CR(cent_overlap,C->Overlaps) CR(cent_samples,C->Samples) CR(cent_err,C->ErrN?C->ErrSum/C->ErrN:-1) CR(cent_followed,C->Followed) CR(cent_states,C->StateMask) CR(cent_acts,C->ActMask) CR(cent_tell,C->MinTell) CR(cent_len,C->Length())
	CR(cent_meals,C->Meals) CR(cent_whips2,C->Whips) CR(cent_x,C->HeadAt().X) CR(cent_y,C->HeadAt().Y) CR(cent_z,C->HeadAt().Z) CR(cent_dist,Foe::Jel(C)?FVector::Dist(C->HeadAt(),Foe::Jel(C)->Com()):0)
	FBotRead RGap(TEXT("attack_gap"),[](const UWorld*W)->double{return Foe::Gov.MinGap;});
	FBotRead RMs(TEXT("foes_ms"),[](const UWorld*W)->double{return Foe::Gov.Frames?Foe::Gov.Ms/Foe::Gov.Frames:0;});
	FBotRead RBits(TEXT("bits"),[](const UWorld*W)->double{int n=0;for(TActorIterator<AFoeBit>It(W);It;++It)n++;return n;});
}
