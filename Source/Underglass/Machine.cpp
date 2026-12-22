#include "Machine.h"
#include "Living.h"
#include "Story.h"
#include "Jelly.h"
#include "Wet.h"
#include "Goo.h"
#include "Sound_.h"
#include "Bot.h"
#include "Underglass.h"
#include "Components/BoxComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "PhysicsEngine/PhysicsConstraintComponent.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Engine/OverlapResult.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"

static UStaticMesh* McMesh(const TCHAR*N){const FString S=N;const TCHAR*Dir=S.StartsWith("SM_MC_")?TEXT("/Game/Lanes/machine"):TEXT("/Game/Mesh");auto*M=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("%s/%s.%s"),Dir,N,N),nullptr,LOAD_NoWarn|LOAD_Quiet);if(!M)UE_LOG(LogUG,Error,TEXT("machine: no mesh %s"),N);return M;}
static const float SlotX=-1940,SlotStep=115,RowY=-640;
static const FVector CapHome(-2680,0,-76),PegHome(-2131,-640,126),TrainAt(-2470,-200,300);

AMachine::AMachine()
{
	PrimaryActorTick.bCanEverTick=true;PrimaryActorTick.TickGroup=TG_PrePhysics;RootComponent=CreateDefaultSubobject<USceneComponent>("Root");RootComponent->SetMobility(EComponentMobility::Movable);
}
UStaticMeshComponent*AMachine::Still(const TCHAR*N,const FVector&P,const FRotator&R,const FVector&S,bool Solid)
{
	auto*C=NewObject<UStaticMeshComponent>(this);C->SetStaticMesh(McMesh(N));C->SetMobility(EComponentMobility::Movable);C->SetGenerateOverlapEvents(false);C->SetupAttachment(RootComponent);
	C->SetCollisionProfileName(Solid?"BlockAllDynamic":"NoCollision");if(Solid){C->SetCollisionResponseToChannel(ECC_GameTraceChannel1,ECR_Block);C->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);}
	C->RegisterComponent();C->SetWorldTransform(FTransform(R,At(P.X,P.Y,P.Z),S));return C;
}
AUGProp*AMachine::Loose(const TCHAR*N,const FVector&P,const FRotator&R,float Mass,FName Stuff,bool Hold)
{
	UStaticMesh*M=McMesh(N);if(!M)return nullptr;const FTransform T(R,At(P.X,P.Y,P.Z));
	auto*A=GetWorld()->SpawnActorDeferred<AUGProp>(AUGProp::StaticClass(),T);A->Mesh->SetStaticMesh(M);A->Mass=Mass;A->Stuff=Stuff;if(Hold)A->Tags.Add("Hold");A->FinishSpawning(T);
	Parts.Add({A,T,0});Keep.Add(A);return A;
}
static UPhysicsConstraintComponent* McJoint(AActor*O,const FVector&P,const FVector&Axis)
{
	auto*C=NewObject<UPhysicsConstraintComponent>(O);C->SetupAttachment(O->GetRootComponent());C->RegisterComponent();C->SetWorldLocationAndRotation(P,FRotationMatrix::MakeFromX(Axis).ToQuat());
	C->SetLinearXLimit(LCM_Locked,0);C->SetLinearYLimit(LCM_Locked,0);C->SetLinearZLimit(LCM_Locked,0);C->SetAngularSwing1Limit(ACM_Locked,0);C->SetAngularSwing2Limit(ACM_Locked,0);C->SetAngularTwistLimit(ACM_Locked,0);C->SetDisableCollision(true);return C;
}
void AMachine::Hinge(AUGProp*P,const FVector&Pivot,const FVector&Axis)
{
	if(!P)return;auto*C=McJoint(this,At(Pivot.X,Pivot.Y,Pivot.Z),Axis);C->SetAngularTwistLimit(ACM_Free,0);C->SetConstrainedComponents(P->Mesh,NAME_None,nullptr,NAME_None);
}
/** free along Axis from where it stands to Travel further on */
void AMachine::Slide(AUGProp*P,const FVector&Axis,float Travel)
{
	if(!P)return;const FVector H=P->GetActorLocation();auto*C=McJoint(this,H,Axis);C->SetLinearXLimit(LCM_Limited,Travel*.5f);C->ConstraintInstance.ProfileInstance.LinearLimit.bSoftConstraint=false;C->ConstraintInstance.ProfileInstance.LinearLimit.Restitution=0;C->SetConstrainedComponents(P->Mesh,NAME_None,nullptr,NAME_None);
	C->ConstraintInstance.SetRefPosition(EConstraintFrame::Frame2,H+Axis*Travel*.5f);
}
void AMachine::BeginPlay()
{
	Super::BeginPlay();
	// 1: two books to climb, and the brass weight waiting at the edge of the top one
	auto Book=[&](float cx,float cy,float z,float s,float yaw){auto*C=Still(TEXT("SM_Book"),FVector(cx,cy,z),FRotator(0,yaw,0),FVector(s));if(C){C->UpdateBounds();const FBox B=C->Bounds.GetBox();C->AddWorldOffset(At(cx,cy,z)-FVector(B.GetCenter().X,B.GetCenter().Y,B.Min.Z));}};
	Book(650,0,0,1,0);Book(486,0,150,.8f,0);
	Weight=Loose(TEXT("SM_MC_Weight"),FVector(520,340,57),FRotator::ZeroRotator,22,"metal");
	// a card splash board on two pencils: however hard it is shoved, the weight drops on the ruler
	// no splash board: the weight leaned on it and never loaded the ruler
	// card side walls make a lane on the book: the weight can only go over the end
	for(int s=-1;s<=1;s+=2)Still(TEXT("SM_MC_Card"),FVector(302,s*100,268),FRotator(0,90,0),FVector(1,1,.2f));
	// a flat card laid on the top book: a level, smooth seat for the marble that ends flush with the gutter
	Still(TEXT("SM_MC_Card"),FVector(392,0,264),FRotator(90,0,0),FVector(1,.96f,1));
	// 2: a long gutter leaning from the top book down to the head of the flat run: nothing to balance, nothing to jam
	Still(TEXT("SM_MC_TroughC"),FVector(-280,0,179),FRotator(10.7f,0,0),FVector(1.17f,1,1));
	Still(TEXT("SM_MC_Stub"),FVector(-280,0,0),FRotator::ZeroRotator,FVector(.6f,1.2f,1.66f),false);
	// 3: the flat run, propped a little higher at the ramp end
	Still(TEXT("SM_MC_TroughC"),FVector(-1080,0,77),FRotator(1.97f,0,0),FVector(.762f,1,1));
	Still(TEXT("SM_MC_Stub"),FVector(-775,0,0),FRotator::ZeroRotator,FVector(.6f,1.2f,.7f),false);Still(TEXT("SM_MC_Stub"),FVector(-1400,128,0),FRotator::ZeroRotator,FVector(.5f,.5f,.6f));
	// gap 1: a length of gutter that has slipped toward you
	TroughB=Loose(TEXT("SM_MC_TroughB"),FVector(-1556,-190,55.5f),FRotator(3.2f,0,0),5,"wood");
	Still(TEXT("SM_MC_TroughC"),FVector(-2153,0,27.7f),FRotator(2.45f,0,0));
	for(int i=0;i<3;i++)Still(TEXT("SM_MC_Stub"),FVector(-1820-i*300,0,-24),FRotator::ZeroRotator,FVector(.7f,1.6f,.3f),false);
	Marble=Loose(TEXT("SM_MC_Marble"),FVector(250,0,298),FRotator::ZeroRotator,9,"glass",true);
	// the puddle that can stand in for the missing piece: the marble alone feels it, and only while you lie there
	Bridge=NewObject<UBoxComponent>(this);Bridge->SetupAttachment(RootComponent);Bridge->SetBoxExtent(FVector(137,62,8));Bridge->SetCollisionObjectType(ECC_WorldDynamic);Bridge->SetCollisionResponseToAllChannels(ECR_Ignore);Bridge->SetCollisionResponseToChannel(ECC_PhysicsBody,ECR_Block);Bridge->SetCollisionEnabled(ECollisionEnabled::NoCollision);Bridge->RegisterComponent();Bridge->SetWorldLocationAndRotation(At(-1556,0,47.5f),FRotator(3.2f,0,0));
	// 4: the crown cap on its thread, the card that stops the marble, the thread's two nails
	// the card stands on two pencils poked out past the edge of the desk
	Still(TEXT("SM_MC_Card"),FVector(-2737,0,0),FRotator::ZeroRotator,FVector(1,1,.55f));for(int s=-1;s<=1;s+=2)Still(TEXT("SM_MC_Card"),FVector(-2688,s*84,0),FRotator(0,90,0),FVector(1,.48f,.36f));for(int s=-1;s<=1;s+=2)Still(TEXT("SM_MC_Pencil"),FVector(-2570,s*86,-9),FRotator(90,0,0),FVector(.7f,.7f,2.1f),false);
	Cap=Loose(TEXT("SM_MC_Cap"),CapHome,FRotator::ZeroRotator,4,"metal");
	Still(TEXT("SM_MC_Arm"),FVector(CapHome.X,150,0),FRotator::ZeroRotator,FVector(1,1.07f,1),true);
	// 5: the matchstick latch
	Peg=Loose(TEXT("SM_MC_Peg"),PegHome,FRotator::ZeroRotator,9,"wood");
	// the train: 12, 24 and 36 teeth of one size
	const float Cx[3]={0,180,480};for(int i=0;i<3;i++){Wheels.Add(Still(*FString::Printf(TEXT("SM_MC_Cog%d"),12*(i+1)),TrainAt+FVector(Cx[i],0,0),FRotator::ZeroRotator,FVector::OneVector,false));Still(TEXT("SM_MC_Pencil"),TrainAt+FVector(Cx[i],40,-TrainAt.Z),FRotator::ZeroRotator,FVector(1.3f,1.3f,(TrainAt.Z+30)/100),false);}
	// 6: the reel on its book wedge
	Still(TEXT("SM_MC_Ramp"),FVector(-1940,RowY,0));
	Reel=Loose(TEXT("SM_MC_Reel"),FVector(-2190,RowY,81),FRotator::ZeroRotator,14,"wood",true);
	// 7: dominoes, two of them missing (slots 4 and 5), with two tall spools standing near by
	for(int i=0;i<9;i++){if(i==4||i==5)continue;const float x=SlotX+SlotStep*i;AUGProp*D=nullptr;if(i==8)D=Loose(TEXT("SM_MC_Book"),FVector(x,RowY,131),FRotator::ZeroRotator,8,"paper",true);else if(i%3==2)D=Loose(TEXT("SM_MC_Packet"),FVector(x,RowY,113),FRotator::ZeroRotator,4,"paper",true);else{D=Loose(TEXT("SM_Matchbox"),FVector(x,RowY,116),FRotator(90,0,0),5,"wood",true);if(D){D->Mesh->UpdateBounds();const FVector O=At(x,RowY,116)-D->Mesh->Bounds.Origin;D->AddActorWorldOffset(O,false,nullptr,ETeleportType::TeleportPhysics);Parts.Last().Home=D->GetActorTransform();D->Mesh->PutAllRigidBodiesToSleep();}}if(D)Dom.Add(D);}
	// gap 3: two spare seed packets wait beside the row. Broad across the push, thin along the fall: they slide where you shove them and still go down like dominoes
	for(int k=0;k<2;k++)if(auto*S=Loose(TEXT("SM_MC_Packet"),FVector(SlotX+SlotStep*(4+k),RowY-170,113),FRotator::ZeroRotator,3,"paper",true))Dom.Add(S);
	// 8: a jam jar lid of water on a cork, and the dry seed beside it
	Still(TEXT("SM_Cork"),FVector(-840,RowY,0),FRotator::ZeroRotator,FVector(.55f,.9f,.4f),false);
	Lid=Loose(TEXT("SM_MC_Lid"),FVector(-840,RowY,61),FRotator::ZeroRotator,5,"metal");
	if(Lid){Water=Still(TEXT("SM_MC_Water"),FVector(-840,RowY,63),FRotator::ZeroRotator,FVector::OneVector,false);Water->AttachToComponent(Lid->Mesh,FAttachmentTransformRules::KeepWorldTransform);}
	Sprout=Still(TEXT("SM_SeedBean"),FVector(-965,RowY-95,14),FRotator(0,30,0),FVector(.3f),false);
	// the pull cord: catch the bell and everything goes back
	Still(TEXT("SM_MC_Arm"),FVector(520,-330,0));Bell=Still(TEXT("SM_MC_Bell"),FVector(520,-470,70),FRotator::ZeroRotator,FVector::OneVector,false);
	Thread=NewObject<UInstancedStaticMeshComponent>(this);Thread->SetupAttachment(RootComponent);Thread->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cylinder.Cylinder")));Thread->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Mat/MI_twine.MI_twine")));Thread->SetCollisionEnabled(ECollisionEnabled::NoCollision);Thread->RegisterComponent();
	R0.Init(Thread,At(CapHome.X,0,110),At(CapHome.X,10,298),188,8);R1.Init(Thread,At(CapHome.X,10,298),At(TrainAt.X,TrainAt.Y,TrainAt.Z+40),290);R2.Init(Thread,At(PegHome.X,PegHome.Y,PegHome.Z+90),At(TrainAt.X+360,TrainAt.Y,TrainAt.Z),FVector::Dist(FVector(PegHome.X,PegHome.Y,PegHome.Z+90),TrainAt+FVector(360,0,0)));
}
void AMachine::ResetAll()
{
	ResetAgain=3; // a toppled stack sometimes keeps a tilt after one teleport: put it all home for a few frames
	for(auto&p:Parts){if(!p.A)continue;auto*M=p.A->Mesh.Get();
		M->SetWorldLocationAndRotation(p.Home.GetLocation(),p.Home.GetRotation(),false,nullptr,ETeleportType::TeleportPhysics);
		// loose ones get a fresh body: a teleported sleeper could wake in its old pose
		if(p.A!=TroughB&&p.A!=Cap&&p.A!=Peg&&p.A!=Lid)M->RecreatePhysicsState();
		M->SetPhysicsLinearVelocity(FVector::ZeroVector);M->SetPhysicsAngularVelocityInRadians(FVector::ZeroVector);M->PutAllRigidBodiesToSleep();p.Away=0;}
	Stage=0;Fallen=0;RunT=0;DoneT=-1;MaxV=0;Quiet=0;bDirty=false;bRewarded=false;Sprouting=-1;WheelA=0;bJammed=false;
	for(int i=0;i<Wheels.Num();i++)if(Wheels[i])Wheels[i]->SetRelativeRotation(FRotator::ZeroRotator);if(Sprout)Sprout->SetWorldScale3D(FVector(.3f));
}
/** The thread from the cap over the wheels to the latch: it can pull, never push. Cap travel out equals latch travel up (12:36 teeth, then a hub three times the drum). */
void AMachine::Cord(float Dt)
{
	if(!Cap||!Peg||!Cap->Mesh->RigidBodyIsAwake()&&!Peg->Mesh->RigidBodyIsAwake())return;
	const float Out=At(0,0,CapHome.Z).Z-Cap->GetActorLocation().Z,In_=Peg->GetActorLocation().Z-At(0,0,PegHome.Z).Z;
	// anything caught between the teeth holds the whole train
	bJammed=false;for(const float Mx:{60.f,300.f}){TArray<FOverlapResult> Ov;FCollisionObjectQueryParams O;O.AddObjectTypesToQuery(ECC_PhysicsBody);O.AddObjectTypesToQuery(ECC_Pawn);if(GetWorld()->OverlapMultiByObjectType(Ov,At(TrainAt.X+Mx,TrainAt.Y,TrainAt.Z),FQuat::Identity,O,FCollisionShape::MakeSphere(16)))bJammed=true;}
	FVector Va=Cap->Mesh->GetPhysicsLinearVelocity(),Vb=Peg->Mesh->GetPhysicsLinearVelocity();
	if(bJammed){Cap->Mesh->SetPhysicsLinearVelocity(FVector(0,0,-6));Peg->Mesh->SetPhysicsLinearVelocity(FVector(0,0,6));return;} // stalled: the thread creeps through
	const float C=Out-In_,G=980*Dt,Rate=-(Va.Z-G)-(Vb.Z-G),Ma=Cap->Mesh->GetMass(),Mb=Peg->Mesh->GetMass();float L=(Rate+.2f*C/Dt)/(1/Ma+1/Mb);
	if(L>0){L=FMath::Min(L,(Ma+Mb)*400);Cap->Mesh->AddImpulse(FVector(0,0,L));Peg->Mesh->AddImpulse(FVector(0,0,L));}
}
void AMachine::Reward()
{
	bRewarded=true;Sprouting=0;const FVector P=At(-965,RowY-95,14);if(auto*W=AWet::Get(GetWorld()))W->Pour(At(-935,RowY-60,90),FVector(-40,-60,-20),30,2.5f);UGSound(this,"bloom",P,1);
	auto*D=GetWorld()->SpawnActorDeferred<ADew>(ADew::StaticClass(),FTransform(P));for(int i=0;i<26;i++){const float a=i*2.4f,r=60+i*7.f;D->Drops.Add(FVector4(P.X+FMath::Cos(a)*r,P.Y+FMath::Sin(a)*r*.6f,P.Z+30+(i%4)*14,11+(i%5)*2));}D->FinishSpawning(FTransform(P));Keep.Add(D);
}
void AMachine::Watch(float Dt)
{
	if(!Marble)return;const FVector O=GetActorLocation();const FVector Mb=Marble->GetActorLocation()-O;const int Was=Stage;
	auto Go=[&](int n,bool c){if(Stage==n-1&&c){Stage=n;UE_LOG(LogUG,Display,TEXT("machine: link %d at %.2f s"),n,RunT);}};
	Go(1,Mb.X<150);
	Go(2,Mb.X<-960);
	Go(3,Mb.X<-1730&&Mb.Z>0);
	Go(4,Cap&&At(0,0,CapHome.Z).Z-Cap->GetActorLocation().Z>50);
	Go(5,Peg&&Peg->GetActorLocation().Z-At(0,0,PegHome.Z).Z>80);
	int n=0;for(auto*D:Dom)if(D&&D->GetActorLocation().Z-O.Z<95)n++;Fallen=n;
	Go(6,n>=1);Go(7,n>=7);
	Go(8,Lid&&FMath::Abs(Lid->Mesh->GetComponentQuat().GetUpVector().Z)<.97f);
	if(Stage>=8&&DoneT<0){DoneT=RunT;}
	if(Stage>=8&&!bRewarded)Reward();
	if(Stage>0&&DoneT<0)RunT+=Dt;
}
void AMachine::Camera(float Dt)
{
	auto*Pc=GetWorld()->GetFirstPlayerController();if(!Pc||!J.IsValid())return;CamHold-=Dt;const bool Press=J->In.Move.Size()>.1f||J->In.Jump||J->In.Aim||J->In.Catch;
	const bool Want=bFollowCamera&&Stage>=1&&!(Stage>=8&&RunT>0&&Sprouting>2.5f)&&CamHold<=0&&Quiet<1.5f;
	if(Press&&bWatching){CamHold=1e9;}
	if(Want&&!Press&&CamHold<=0)
	{
		const AUGProp*F=Stage<4?Marble:Stage<5?Cap:Stage<6?Reel:nullptr;FVector T=F?F->GetActorLocation():At(SlotX+SlotStep*FMath::Min(8,Fallen),RowY,110);if(Stage==4)T=At(TrainAt.X+180,TrainAt.Y,TrainAt.Z-60);if(Stage>=8)T=At(-920,RowY,80);
		const FVector E=T+FVector(Stage>=8?-200:120,-900,520);
		if(!Eye){Eye=GetWorld()->SpawnActor<ACameraActor>(E,FRotator::ZeroRotator);Eye->GetCameraComponent()->SetFieldOfView(48);Eye->GetCameraComponent()->bConstrainAspectRatio=false;}
		const FVector P=bWatching?FMath::VInterpTo(Eye->GetActorLocation(),E,Dt,2.2f):E;Eye->SetActorLocationAndRotation(P,(T-P).Rotation());if(!bWatching){bWatching=true;Pc->SetViewTargetWithBlend(Eye,.7f,VTBlend_Cubic);}
	}
	else if(bWatching){bWatching=false;Pc->SetViewTargetWithBlend(J.Get(),Press?.2f:.8f,VTBlend_Cubic);}
}
void AMachine::Log() const
{
	const FVector O=GetActorLocation();FString S;for(auto&p:Parts)if(p.A){const FVector L=p.A->GetActorLocation()-O;const FRotator R=p.A->GetActorRotation();S+=FString::Printf(TEXT(" %s(%.0f,%.0f,%.0f|%.0f)"),*p.A->Mesh->GetStaticMesh()->GetName().RightChop(3),L.X,L.Y,L.Z,R.Pitch);}
	UE_LOG(LogUG,Display,TEXT("machine: stage %d t %.1f vmax %.0f dom %d jam %d ms %.3f |%s"),Stage,RunT,MaxV,Fallen,bJammed,Ms,*S);
}
void AMachine::Setup()
{
	for(auto&p:Parts)if(p.A){auto*M=p.A->Mesh.Get();M->BodyInstance.CustomSleepThresholdMultiplier=1;M->BodyInstance.UpdatePhysicsFilterData();M->SetAngularDamping(.06f);M->SetLinearDamping(.02f);M->SetUseCCD(true);M->PutAllRigidBodiesToSleep();}
	if(TroughB)TroughB->Mesh->SetLinearDamping(6); // cane drags on cork: it stays where you leave it
	if(Marble){Marble->Mesh->BodyInstance.CustomSleepThresholdMultiplier=.02f;Marble->Mesh->BodyInstance.UpdatePhysicsFilterData();} // a gently started marble must not doze off on the slope
	if(Marble){Marble->Mesh->SetAngularDamping(0);Marble->Mesh->SetLinearDamping(0);}
	Slide(TroughB,FVector(0,1,0),190);Slide(Cap,FVector(0,0,-1),140);Slide(Peg,FVector(0,0,1),140);Hinge(Lid,FVector(-840,RowY,53),FVector(0,1,0));bSet=true;
}
void AMachine::Tick(float Dt)
{
	Super::Tick(Dt);if(ResetAgain>0){const int n=ResetAgain-1;ResetAll();ResetAgain=n;return;}if(!bSet){if(!Marble||!Marble->HasActorBegunPlay())return;Setup();}if(!J.IsValid()){J=Cast<AJelly>(UGameplayStatics::GetPlayerPawn(this,0));if(!J.IsValid())return;}
	const double T0=FPlatformTime::Seconds();Dt=FMath::Min(Dt,.033f);const FVector C=J->Com();const float Dist=FVector::Dist(C,At(-1100,-200,100)),Rad=50*J->Size;
	bool Awake=false;for(auto&p:Parts)if(p.A&&p.A->Mesh->RigidBodyIsAwake()){Awake=true;const float v=p.A->Mesh->GetPhysicsLinearVelocity().Size();MaxV=FMath::Max(MaxV,v);if(v>4000)p.A->Mesh->SetPhysicsLinearVelocity(p.A->Mesh->GetPhysicsLinearVelocity()*(4000/v));}
	if(!Awake&&Dist>5500&&!bDirty){Ms=(FPlatformTime::Seconds()-T0)*1000;return;}
	Quiet=Awake?0:Quiet+Dt;if(Stage>0||Awake)bDirty=true;
	// what has left the desk comes back after half a minute; the whole machine after 45 s out of sight
	for(auto&p:Parts)if(p.A){const FVector L=p.A->GetActorLocation()-GetActorLocation();const bool Gone=L.Z<-300||FMath::Abs(L.X+700)>2150||FMath::Abs(L.Y+50)>1050;p.Away=Gone?p.Away+Dt:0;if(p.Away>30){auto*M=p.A->Mesh.Get();M->SetPhysicsLinearVelocity(FVector::ZeroVector);M->SetPhysicsAngularVelocityInRadians(FVector::ZeroVector);M->SetWorldTransform(p.Home,false,nullptr,ETeleportType::TeleportPhysics);p.Away=0;}}
	FarT=Dist>4500?FarT+Dt:0;if(FarT>45&&bDirty){ResetAll();FarT=0;}
	BellCool-=Dt;if(Bell&&J->In.Catch&&BellCool<=0&&FVector::Dist(C,Bell->GetComponentLocation())<Rad+120){BellCool=2;UGSound(this,"frost_clink",Bell->GetComponentLocation(),1);ResetAll();}
	if(Bell)Bell->SetWorldRotation(FRotator(BellCool>0?14*BellCool*FMath::Sin(BellCool*17):0,0,2.5f*FMath::Sin(GetWorld()->GetTimeSeconds()*1.3f)));
	// a sleeping thing does not notice its support leaving
	if(Awake&&Stage>0)for(auto&p:Parts)if(p.A&&(p.A==Marble||p.A==Reel||p.A==Cap||p.A==Peg)&&!p.A->Mesh->RigidBodyIsAwake()){if((p.A==Marble&&Stage>=1&&Stage<4)||((p.A==Cap||p.A==Peg)&&Stage>=3&&Stage<5)||(p.A==Reel&&Stage==5))p.A->Mesh->WakeRigidBody();}
	const bool Lying=J->Melt>.6f&&FMath::Abs(C.X-At(-1556,0,0).X)<150&&FMath::Abs(C.Y-GetActorLocation().Y)<80+Rad&&C.Z-GetActorLocation().Z<90+Rad;
	Bridge->SetCollisionEnabled(Lying?ECollisionEnabled::QueryAndPhysics:ECollisionEnabled::NoCollision);
	Cord(Dt);Watch(Dt);Camera(Dt);
	if(Cap&&Wheels.Num()==3){const float Out=FMath::Max(0.f,At(0,0,CapHome.Z).Z-Cap->GetActorLocation().Z);const float a=Out/40.f;if(!bJammed&&FMath::Abs(a-WheelA)>.002f){if(FMath::FloorToInt(a/.5236f)!=FMath::FloorToInt(WheelA/.5236f)&&Wheels[0]){const FVector Pw=Wheels[0]->GetComponentLocation();UGContact(this,"wood",Pw,420,40,60);UGContact(this,"brass",Pw,220,14,40);}WheelA=a;const float K[3]={1,-.5f,1.f/3};for(int i=0;i<3;i++)if(Wheels[i])Wheels[i]->SetWorldRotation(FQuat(FVector(0,1,0),a*K[i]));}
		const FVector Nail=At(CapHome.X,10,298),Drum=At(TrainAt.X,TrainAt.Y,TrainAt.Z+40),Hub=At(TrainAt.X+360,TrainAt.Y,TrainAt.Z);
		if(Awake){R0.Step(Thread,Cap->GetActorLocation()+FVector(0,0,150),Nail,FVector::Dist(Cap->GetActorLocation()+FVector(0,0,150),Nail),Dt);R1.Step(Thread,Nail,Drum,290,Dt);if(Peg)R2.Step(Thread,Peg->GetActorLocation()+FVector(0,0,90),Hub,R2.Len,Dt);Thread->MarkRenderStateDirty();}}
	if(Sprouting>=0&&Sprouting<3){Sprouting+=Dt;const float e=FMath::Min(1.f,Sprouting/1.8f);if(Sprout)Sprout->SetWorldScale3D(FVector(.3f+.35f*e+.06f*FMath::Sin(e*9)*(1-e)));}
	Ms=(FPlatformTime::Seconds()-T0)*1000;
}
static AMachine*TheMc(const UWorld*W){for(TActorIterator<AMachine>It(const_cast<UWorld*>(W));It;++It)return*It;return nullptr;}
static FBotWord McLog(TEXT("mc_log"),[](UWorld*W,const TArray<FString>&){if(auto*M=TheMc(W))M->Log();});
static FBotWord McReset(TEXT("mc_reset"),[](UWorld*W,const TArray<FString>&){if(auto*M=TheMc(W))M->ResetAll();});
static FBotWord McCam(TEXT("mc_cam"),[](UWorld*W,const TArray<FString>&A){if(auto*M=TheMc(W))M->bFollowCamera=A.Num()&&FCString::Atoi(*A[0])>0;});
static FBotRead McStage(TEXT("mc_stage"),[](const UWorld*W){auto*M=TheMc(W);return M?double(M->Stage):-1.;});
static FBotRead McDom(TEXT("mc_dom"),[](const UWorld*W){auto*M=TheMc(W);return M?double(M->Fallen):-1.;});
static FBotRead McTime(TEXT("mc_t"),[](const UWorld*W){auto*M=TheMc(W);return M?double(M->DoneT):-1.;});
static FBotRead McVmax(TEXT("mc_vmax"),[](const UWorld*W){auto*M=TheMc(W);return M?double(M->MaxV):-1.;});
static FBotRead McMs(TEXT("mc_ms"),[](const UWorld*W){auto*M=TheMc(W);return M?double(M->Ms):-1.;});
