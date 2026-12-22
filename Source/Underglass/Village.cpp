#include "Village.h"
#include "Underglass.h"
#include "Bot.h"
#include "Goo.h"
#include "Wet.h"
#include "Story.h"
#include "Sound_.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Kismet/GameplayStatics.h"

// ---------------------------------------------------------------- the plan, in ue_world units (x100 uu); heights above the suitcase floor
static FVector W(float x,float y,float z=0){return FVector(x*100,y*100,-2770+z*100);}
static const float LaneY=-31.5f,Top=.065f; // boards
static float RR(float a,float b){return FMath::FRandRange(a,b);}
static UStaticMesh* VM(const TCHAR*N){const FString S(N);const TCHAR*Dir=S.StartsWith(TEXT("SM_V_"))?TEXT("/Game/Lanes/village"):TEXT("/Game/Mesh");return LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("%s/%s.%s"),Dir,N,N),nullptr,LOAD_NoWarn|LOAD_Quiet);}
static const float CogT[6][3]={{-2.55f,1.15f,.72f},{-1.17f,1.45f,.66f},{.10f,.92f,.72f},{1.43f,1.50f,.72f},{2.62f,2.28f,.66f},{-1.30f,2.55f,.46f}};
static const float CogDir[6]={1,-1,1,-1,1,1};
static const float BoardX=10.6f,BoardY=-34.15f; // lashed to the face of the glasshouse column
static const float LampAt[6][3]={{8.4f,-33.5f,0},{12.8f,-29.5f,180},{17.0f,-29.5f,180},{21.25f,-33.55f,0},{27.2f,-33.5f,0},{31.0f,-29.5f,180}};
static const float StallX[3]={19.8f,22.7f,25.6f};
static const FVector2D WellAt(16.2f,-35.2f),DrumAt(29.0f,-35.0f),HomeAt(9.0f,-28.2f),PostAt(6.2f,-30.3f),JarAt(5.3f,-32.7f),ArchAt(19.f,-27.4f),TowerAt(27.6f,-39.2f),BandAt(30.6f,-38.7f),LiftAt(5.4f,-37.6f),TreadAt(6.2f,-35.0f);
static const FVector2D Puddles[2]={{27.6f,-30.7f},{13.4f,-32.4f}};
static const TCHAR* IsmNames[]={TEXT("SM_V_LouseBody"),TEXT("SM_V_LouseHead"),TEXT("SM_V_ShieldBody"),TEXT("SM_V_ShieldHead"),TEXT("SM_V_SpringBody"),TEXT("SM_V_SpringHead"),TEXT("SM_V_GrubBody"),TEXT("SM_V_GrubHead"),TEXT("SM_V_RavelBody"),TEXT("SM_V_Antenna"),TEXT("SM_V_LegA"),TEXT("SM_V_LegB"),TEXT("SM_V_BeadCap"),TEXT("SM_V_Broom"),TEXT("SM_V_Sack"),TEXT("SM_V_FishRod")};
enum{iLB,iLH,iSB,iSH,iPB,iPH,iGB,iGH,iRB,iAnt,iLegA,iLegB,iCap,iBroom,iSack,iRod,iNum};

AUGVillage::AUGVillage(){PrimaryActorTick.bCanEverTick=true;PrimaryActorTick.TickGroup=TG_PrePhysics;RootComponent=CreateDefaultSubobject<USceneComponent>("Root");RootComponent->SetMobility(EComponentMobility::Movable);}

UStaticMeshComponent* AUGVillage::Mk(const TCHAR*N,const FVector&At,const FRotator&R,float Sc,bool Solid,bool Shadow)
{
	auto*C=NewObject<UStaticMeshComponent>(this);C->SetStaticMesh(VM(N));C->SetMobility(EComponentMobility::Movable);C->SetGenerateOverlapEvents(false);C->SetupAttachment(RootComponent);
	C->SetCollisionEnabled(Solid?ECollisionEnabled::QueryAndPhysics:ECollisionEnabled::NoCollision);C->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);C->SetCollisionResponseToChannel(ECC_GameTraceChannel1,ECR_Block);C->SetCastShadow(Shadow);C->RegisterComponent();
	C->SetWorldLocationAndRotation(At,R);C->SetWorldScale3D(FVector(Sc));return C;
}
void AUGVillage::BeginPlay(){Super::BeginPlay();SetActorLocation(W(19,-34));}

void AUGVillage::Setup()
{
	bSetup=true;Isms.Reset();Buf.SetNum(iNum);
	for(int i=0;i<iNum;i++){auto*C=NewObject<UInstancedStaticMeshComponent>(this);C->SetStaticMesh(VM(IsmNames[i]));C->SetMobility(EComponentMobility::Movable);C->SetupAttachment(RootComponent);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetCastShadow(i!=iAnt);C->RegisterComponent();C->SetWorldTransform(FTransform::Identity);Isms.Add(C);}
	// the cog train and what it drives
	for(int i=0;i<6;i++)Cogs.Add(Mk(i%2?TEXT("SM_V_CogButton"):TEXT("SM_V_CogCap"),W(BoardX+CogT[i][0],BoardY+.34f,CogT[i][1]),FRotator::ZeroRotator,CogT[i][2]*.95f,true));
	Treadle=Mk(TEXT("SM_V_Treadwheel"),W(TreadAt.X,TreadAt.Y,1.45f),FRotator::ZeroRotator,1,true);
	Plate=Mk(TEXT("SM_V_LiftPlate"),W(LiftAt.X,LiftAt.Y+.0f,.1f),FRotator::ZeroRotator,1,true);
	for(int i=0;i<5;i++)Cloths.Add(Mk(i%3==0?TEXT("SM_V_ClothA"):i%3==1?TEXT("SM_V_ClothB"):TEXT("SM_V_ClothC"),W(16+i*2,-36.9f,3.4f)));
	for(int i=0;i<60;i++)Ropes.Add(Mk(TEXT("SM_V_RopeSeg"),W(19,-36,0),FRotator::ZeroRotator,.01f,false,false));
	// lamps
	for(int i=0;i<6;i++){const FRotator R(0,LampAt[i][2],0);Mk(TEXT("SM_V_Lamp"),W(LampAt[i][0],LampAt[i][1],0),R,1,false);auto*B=Mk(TEXT("SM_V_Bulb"),W(LampAt[i][0],LampAt[i][1],0)+R.RotateVector(FVector(0,48,150)),R,1,false,false);Bulbs.Add(B);auto*M=B->CreateDynamicMaterialInstance(0);BulbMat.Add(M);}
	// the firefly jar: the light the lamps want
	Mk(TEXT("SM_V_Bottle"),W(JarAt.X,JarAt.Y,0),FRotator::ZeroRotator,1.15f,true);
	for(int i=0;i<3;i++){auto*B=Mk(TEXT("SM_V_Bulb"),W(JarAt.X,JarAt.Y,.5f),FRotator::ZeroRotator,.3f,false,false);if(auto*M=B->CreateDynamicMaterialInstance(0))M->SetScalarParameterValue("Glow",.8f);Bulbs.Add(B);}
	// windows: shutters that shut when the town is upset, and panes that light at evening
	auto Win=[&](float x,float y,float z,float w){for(int s=0;s<2;s++)Shutters.Add(Mk(TEXT("SM_V_Shutter"),W(x+(s?w:-w)*.5f,y,z),FRotator::ZeroRotator,w/.66f,false,false));};
	Win(9.55f,-37.3f,.72f,.62f);Win(8.25f,-37.35f,2.05f,.62f);Win(25.65f,-38.82f,1.6f,.46f);
	for(TActorIterator<AStaticMeshActor>It(GetWorld());It;++It)if(It->ActorHasTag("V.House")){auto*C=It->GetStaticMeshComponent();for(int i=0;i<C->GetNumMaterials();i++){auto*M=C->GetMaterial(i);if(M&&M->GetName()==TEXT("M_VGlow"))WinMat.Add(C->CreateDynamicMaterialInstance(i));}}
	const FVector Lp[4]={W(17.8f,-31.2f,3.6f),W(8.8f,-33.6f,3.4f),W(27.8f,-32.6f,3.8f),W(27.6f,-40.6f,8.2f)};
	for(int i=0;i<4;i++){auto*L=NewObject<UPointLightComponent>(this);L->SetupAttachment(RootComponent);L->RegisterComponent();L->SetWorldLocation(Lp[i]);L->SetLightColor(i==3?FLinearColor(1.f,.78f,.48f):FLinearColor(1.f,.60f,.26f));L->SetCastShadows(false);L->SetAttenuationRadius(i==3?2600:1700);L->SetSourceRadius(i==3?90:30);Lights.Add(L);}
	// well, rope handle, ring, clock hands, music barrel, water wheel, brushes, the cap she cannot look at, the measuring thread
	Handle=Mk(TEXT("SM_V_Handle"),W(17.9f,-33.45f,Top));
	Ring=Mk(TEXT("SM_V_Ring"),W(DrumAt.X,DrumAt.Y,1.3f)+FVector(0,0,RingZ));
	HandH=Mk(TEXT("SM_V_HandH"),W(TowerAt.X,TowerAt.Y+.44f,4.55f));HandM=Mk(TEXT("SM_V_HandM"),W(TowerAt.X,TowerAt.Y+.48f,4.55f));
	Barrel=Mk(TEXT("SM_V_MusicDrum"),W(BandAt.X,BandAt.Y+.05f,1.25f),FRotator::ZeroRotator,.95f);
	Wheel=Mk(TEXT("SM_V_WaterWheel"),W(36.3f,-28.6f,1.62f),FRotator::ZeroRotator,1);
	for(int s=0;s<2;s++)Brushes.Add(Mk(TEXT("SM_V_Brush"),W(ArchAt.X+(s?2.25f:-2.25f),ArchAt.Y,2.2f)));
	Scare=Mk(TEXT("SM_V_Cap"),W(StallX[0]+.75f,-35.28f,1.72f),FRotator::ZeroRotator,1.15f);
	Thread=Mk(TEXT("SM_V_RopeSeg"),W(19,-36,0),FRotator::ZeroRotator,.001f,false,false);
	// somebody lives behind the west mouse hole
	for(int i=0;i<2;i++){auto*E=Mk(TEXT("SM_V_Bulb"),W(4.12f,-38.6f+(i?.13f:-.13f),.42f),FRotator::ZeroRotator,.16f,false,false);if(auto*M=E->CreateDynamicMaterialInstance(0))M->SetScalarParameterValue("Glow",.45f);Eyes.Add(E);}
	// what each stall wants, hung where it can be seen
	const TCHAR*Want[3]={TEXT("SM_V_Bead"),TEXT("SM_Marble"),TEXT("SM_Cork")};const float Ws[3]={.62f,.55f,.3f};
	for(int i=0;i<3;i++){Mk(TEXT("SM_V_WantString"),W(StallX[i]-.55f,-34.42f,2.5f));Mk(Want[i],W(StallX[i]-.55f,-34.38f,1.78f-(i==1?.14f:.12f)),FRotator::ZeroRotator,Ws[i],false,false);}
	// loose things
	for(TActorIterator<AActor>It(GetWorld());It;++It){auto*A=*It;if(A->ActorHasTag("V.Bucket"))Bucket=A;if(A->ActorHasTag("V.Parcel")){Parcel=A;ParcelHome=A->GetActorLocation();ParcelSize=A->GetActorScale3D().X;}
		auto*C=Cast<UStaticMeshComponent>(A->GetRootComponent());if(C&&C->IsSimulatingPhysics()&&FVector::Dist2D(A->GetActorLocation(),W(19,-33))<2600)Loose.Add(A);}
	Homes.Reset();for(auto&a:Loose)Homes.Add(a->GetActorTransform());
	People();
	// rubbed clean where everyone walks
	if(auto*Wt=AWet::Get(GetWorld()))for(float x=5;x<33.5f;x+=1.1f)Wt->Wipe(W(x,LaneY+RR(-.3f,.3f),.1f),170,1);
	if(J.IsValid())J->OnEvent.AddWeakLambda(this,[this](const FJellyEvent&E){if(E.Kind!=FJellyEvent::Jump&&E.Kind!=FJellyEvent::Launch)return;for(auto&F:Folk)if(F.Name==TEXT("Pip")&&(F.S==Look||F.S==Go||F.S==Do)&&FVector::Dist(F.P,J->Com())<1100){F.Way.Reset();F.V=FVector(0,0,420);F.Flip=-.7f;}});
}
// ---------------------------------------------------------------- who lives here
void AUGVillage::People()
{
	auto Add=[&](const TCHAR*N,EKind K,float Sc,std::initializer_list<FStop> D){FFolk F;F.Name=N;F.Kind=K;F.Sc=Sc;for(auto&s:D)F.Day.Add(s);F.Phase=RR(0,9);F.Clock=RR(0,20);F.P=W(F.Day[0].At.X,F.Day[0].At.Y,0);F.Yaw=F.Day[0].Face;F.T=-RR(0,3);for(int i=0;i<14;i++){F.Foot[i]=F.From[i]=F.To[i]=F.P;F.Lift[i]=1;}Folk.Add(F);};
	const float Fr=90,Bk=-90; // facing +y (the front) or -y
	//                                      where                 doing      s    facing
	Add(TEXT("Tuppence"),Shield,1.05f,{{{19.8f,-34.15f},Sell,14,Fr},{{21.0f,-33.2f},Gossip,7,0},{{17.6f,-32.6f},Sweep,8,Bk},{{19.8f,-34.15f},Sell,12,Fr},{{12.6f,-30.6f},Sit,8,Fr}});
	Add(TEXT("Grandmother Plate"),Louse,1.15f,{{{17.0f,-34.3f},Measure,9,180},{{15.0f,-33.1f},Gossip,8,Bk},{{19.0f,-30.2f},Measure,7,Fr},{{24.4f,-33.0f},Measure,7,Bk},{{15.8f,-33.2f},Sit,9,Fr}});
	Add(TEXT("The Warden"),Grub,1.25f,{{{17.75f,-29.5f},Snooze,9999,170}});
	Add(TEXT("Pip"),Spring,1.0f,{{{23.0f,-30.4f},Play,6,Fr},{{14.2f,-29.0f},Bathe,6,Fr},{{29.0f,-33.3f},Play,7,Bk},{{10.4f,-30.4f},Sit,5,Fr},{{25.0f,-32.4f},Play,5,0}});
	Add(TEXT("Madame Ravel"),Spider,1.0f,{{{23.0f,-29.3f},Knit,22,-70},{{22.0f,-30.6f},Gossip,7,Fr},{{27.2f,-33.0f},Hang,9,Bk},{{23.0f,-29.3f},Knit,18,-70},{{17.0f,-30.2f},Sit,8,Fr}});
	Add(TEXT("Mrs Peg"),Shield,.98f,{{{14.6f,-29.2f},Hang,10,Fr},{{17.0f,-36.6f},Hang,9,Bk},{{15.4f,-33.4f},Draw,8,Bk},{{9.6f,-30.0f},Sweep,9,Fr},{{13.6f,-30.4f},Sit,6,0}});
	Add(TEXT("Old Tack"),Louse,1.0f,{{{6.2f,-34.3f},Tread,30,0},{{8.6f,-32.6f},Sit,6,Fr},{{5.9f,-30.6f},Sweep,7,0},{{8.0f,-32.7f},Gossip,7,180},{{6.2f,-34.3f},Tread,26,0}});
	Add(TEXT("Postman Crumb"),Shield,1.0f,{{{30.4f,-31.9f},Post,7,0},{{6.8f,-30.6f},Post,5,180},{{22.0f,-33.0f},Gossip,6,180},{{32.4f,-30.4f},Sit,5,Fr},{{12.0f,-32.4f},Carry,3,180}});
	Add(TEXT("Hum"),Louse,.92f,{{{30.6f,-37.3f},Conduct,14,Bk},{{27.4f,-33.1f},Sit,6,Fr},{{32.6f,-33.2f},Sweep,8,180},{{24.6f,-30.6f},Gossip,6,Fr},{{30.6f,-37.3f},Conduct,11,Bk}});
	Add(TEXT("Lint"),Shield,.92f,{{{22.7f,-34.15f},Sell,18,Fr},{{21.4f,-33.1f},Gossip,6,180},{{23.4f,-30.2f},Sweep,7,Fr},{{22.7f,-34.15f},Sell,15,Fr},{{26.8f,-30.4f},Fish,9,Fr}});
	Add(TEXT("Oddment"),Louse,.9f,{{{25.6f,-34.15f},Sell,16,Fr},{{30.2f,-29.4f},Fish,10,Fr},{{27.4f,-33.1f},Sit,5,180},{{25.6f,-34.15f},Sell,13,Fr},{{16.4f,-30.4f},Carry,4,Fr}});
	Add(TEXT("Mote"),Spring,.9f,{{{27.6f,-33.2f},Play,6,0},{{20.0f,-30.4f},Play,5,Fr},{{30.6f,-32.6f},Sit,5,Bk},{{13.0f,-31.0f},Play,6,180},{{9.2f,-30.2f},Rest,7,Fr}});
	Add(TEXT("Burr"),Spring,.82f,{{{21.0f,-31.0f},Play,5,180},{{30.0f,-33.2f},Play,6,180},{{16.4f,-32.0f},Play,5,Fr},{{31.6f,-30.4f},Fish,8,Fr},{{11.2f,-32.6f},Sit,6,Fr}});
	Add(TEXT("Fig"),Spring,.76f,{{{12.0f,-30.2f},Play,5,Fr},{{6.6f,-33.0f},Sit,7,Bk},{{18.0f,-32.2f},Carry,3,0},{{26.0f,-31.6f},Play,6,Fr},{{24.0f,-33.0f},Rest,6,Bk}});
}
float AUGVillage::GroundAt(const FVector&P,float Old)const
{
	FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(VillageGround),false,this);if(J.IsValid())Q.AddIgnoredActor(J.Get());
	if(GetWorld()->LineTraceSingleByChannel(H,FVector(P.X,P.Y,Old+38),FVector(P.X,P.Y,Old-90),ECC_GameTraceChannel1,Q)&&!H.bStartPenetrating)return H.ImpactPoint.Z;return Old>-2760?Old-4:FMath::Max(Old,-2800.f);
}
void AUGVillage::Route(FFolk&F,const FVector2D&D)
{
	// out to the lane, along it, and in again; each keeps to their own line
	F.Way.Reset();const float off=((int32)(F.Phase*7)%7-3)*.28f;const float x=F.P.X/100,y=F.P.Y/100;
	if(FMath::Abs(x-D.X)>1.6f){F.Way.Add(W(x,LaneY+off));
		F.Way.Add(W(D.X,LaneY+off));}
	F.Way.Add(W(D.X,D.Y));
}
void AUGVillage::Next(FFolk&F){F.Step=(F.Step+1)%F.Day.Num();Route(F,F.Day[F.Step].At);To(F,Go);}
void AUGVillage::Fling(int32 I,const FVector&Vel)
{
	FFolk&F=Folk[I];if(F.Kind==Grub){F.Flip+=UE_PI*2;UGSound(this,"leaf_brush",F.P,.5f);return;} // the Warden only rolls over
	if(F.S==Flung||F.S==Back)return;Knocks++;Frights++;F.V=Vel;F.Way.Reset();To(F,Flung);UGSound(this,"woodlouse_flip",F.P,.7f,1.3f);
	if(auto*G=AGoo::Get(GetWorld()))G->Dust(F.P+FVector(0,0,8),FVector::UpVector,320,6,14);
	RamT=14;if(++Rams>=3){Rams=0;Smash();}
}
void AUGVillage::Smash(){SmashT=40;for(auto&F:Folk)if((F.S==Go||F.S==Do||F.S==Look)&&F.Kind!=Grub){To(F,Hide);F.Way.Reset();Frights++;}UGSound(this,"woodlouse_curl",W(19,-32,1),1);}
void AUGVillage::Cheer(float Secs){if(GreetCool>0||SmashT>0)return;GreetT=Secs;GreetCool=Secs+12;Greets++;for(auto&F:Folk)if((F.S==Go||F.S==Do||F.S==Look||F.S==Hide)&&F.Kind!=Grub){F.Way.Reset();To(F,Greet);}UGSound(this,"bloom",J.IsValid()?J->Com():W(19,-32,1),.8f);}

void AUGVillage::One(int32 I,FFolk&F,float Dt)
{
	AJelly*j=J.Get();F.T+=Dt;F.Clock+=Dt;F.Cool-=Dt;const float R=50*j->Size;const FVector C=j->Com(),JV=j->Vel();
	const FVector Mid=F.P+FVector(0,0,16*F.Sc);const FVector D=C-Mid;const float d2=D.Size2D(),gap=D.Size()-R-17*F.Sc;const float Sp=JV.Size();
	auto Face=[&](float y,float rate){F.Yaw+=FMath::Clamp(FMath::FindDeltaAngleDegrees(F.Yaw,y),-rate*Dt,rate*Dt);};
	const float ToJ=FMath::RadiansToDegrees(FMath::Atan2(D.Y,D.X));
	// ---- off the ground
	if(F.S==Flung)
	{
		F.V.Z-=980*Dt;FVector Nx=F.P+F.V*Dt;FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(VillageFall),false,this);Q.AddIgnoredActor(j);
		if(GetWorld()->LineTraceSingleByChannel(H,F.P+FVector(0,0,6),Nx-FVector(0,0,2),ECC_GameTraceChannel1,Q)){const FVector n=H.ImpactNormal;Nx=H.ImpactPoint+n*3;const float vn=FVector::DotProduct(F.V,n);if(vn<0)F.V-=n*vn*1.45f;F.V*=.62f;if(vn<-200)UGSound(this,"thud_wood",Nx,.35f,1.5f);if(n.Z>.6f&&F.V.Size()<90){F.Ground=Nx.Z-3;Nx.Z=F.Ground;To(F,Back);F.V=FVector::ZeroVector;F.Helps=-1;}}
		if(Nx.Z<-2800){Nx.Z=-2800;F.V=FVector::ZeroVector;F.Ground=-2800;To(F,Back);}
		Nx.X=FMath::Clamp(Nx.X,420.,3380.);Nx.Y=FMath::Clamp(Nx.Y,-4080.,-2440.);F.P=Nx;F.Flip+=Dt*(7+F.Phase*.4f);return;
	}
	if(F.S==Back)
	{
		F.Flip=FMath::FInterpTo(F.Flip,UE_PI*FMath::RoundToFloat((F.Flip-UE_PI)/(2*UE_PI))*2+UE_PI,Dt,9);
		int Near=0;for(int k=0;k<Folk.Num();k++)if(Folk[k].S==Help&&Folk[k].Helps==I&&FVector::Dist2D(Folk[k].P,F.P)<75&&Folk[k].T>.8f)Near++;
		if(F.T>1.2f){int Have=0;for(auto&o:Folk)if(o.S==Help&&o.Helps==I)Have++;
			while(Have<2){int Best=-1;float Bd=1e9;for(int k=0;k<Folk.Num();k++){auto&o=Folk[k];if(k==I||o.Kind==Grub||!(o.S==Go||o.S==Do||o.S==Look))continue;const float d=FVector::Dist2D(o.P,F.P);if(d<Bd){Bd=d;Best=k;}}if(Best<0)break;auto&o=Folk[Best];o.Helps=I;o.Way.Reset();To(o,Help);Have++;}}
		if((Near&&F.T>2.4f)||F.T>11){if(Near){Rescues++;}To(F,Rising);for(auto&o:Folk)if(o.S==Help&&o.Helps==I){o.Helps=-1;To(o,Look);}UGSound(this,"woodlouse_curl",F.P,.4f,1.6f);}
		return;
	}
	if(F.S==Rising){F.Flip=FMath::FInterpTo(F.Flip,UE_PI*2*FMath::CeilToFloat(F.Flip/(2*UE_PI)-.05f),Dt,7);if(F.T>.6f){F.Flip=0;To(F,Look);}return;}
	F.Ground=F.P.Z;if(F.S==Go||F.S==Help||F.S==Greet||F.P.Z!=F.Ground||F.V.Z!=0||(F.NextTrace-=Dt)<=0){F.NextTrace=.1f+.005f*I;F.Ground=GroundAt(F.P,F.P.Z);}
	// ---- what the jelly does to them
	const bool Moved=F.S==Go;
	if(F.S!=Ride&&gap<0&&FMath::Abs(D.Z)<R+55)
	{
		const float Rel=(JV-F.V).Size();
		if(Rel>235&&F.Cool<0){F.Cool=1.2f;FVector Away=(-D).GetSafeNormal2D();Fling(I,JV*.62f+Away*170+FVector(0,0,190+Rel*.28f));j->Body.Impulse(Gel::V3((float)-JV.X*.015f,(float)-JV.Y*.015f,0));return;}
		if(j->Size>1.85f&&Sp<200&&F.Kind!=Grub&&F.Cool<0&&SmashT<=0){F.Way.Reset();To(F,Ride);const float a=I*2.399f;F.Ride=FVector(FMath::Cos(a)*.62f,FMath::Sin(a)*.62f,.0f);F.Ride.Z=FMath::Sqrt(FMath::Max(.05f,1-F.Ride.SizeSquared2D()));return;}
		// a gentle nudge: shoved along, offended, and curious
		FVector Away=(-D).GetSafeNormal2D();F.P+=Away*FMath::Min(-gap,260*Dt+2);if(F.Kind==Grub){F.Flip+=Dt*2.2f*FMath::Sign(Away.X+.01f);}else{if(F.Cool<0){Nudges++;F.Cool=.9f;F.V=Away*90+FVector(0,0,150);UGSound(this,"leaf_brush",F.P,.35f,1.6f);}if(F.S==Go||F.S==Do){F.Way.Reset();To(F,Look);}}
	}
	if(F.Kind!=Grub&&F.S!=Ride&&F.S!=Hide&&F.S!=Greet&&Sp>430&&d2<R+430&&D.Z<R+250&&FVector::DotProduct(FVector(JV.X,JV.Y,0).GetSafeNormal(),(-D).GetSafeNormal2D())>.8f)
	{ // something big is coming
		Frights++;F.Way.Reset();To(F,Hide);if(F.Kind==Spring){F.V=(-D).GetSafeNormal2D().RotateAngleAxis(RR(-70,70),FVector::UpVector)*330+FVector(0,0,430);}UGSound(this,F.Kind==Louse?"woodlouse_curl":"leaf_brush",F.P,.5f,1.4f);
	}
	// ---- walking and doing
	const bool Watching=F.S==Look;float Speed=0;FVector Goal=F.P;
	// their own small noises: a hello, a broom, a price called out
	if(F.Kind!=Grub&&d2<900){const float Beat_=FMath::Fmod(F.Clock,F.S==Greet?1.6f+.13f*(I%5):6.5f+.4f*(I%5));
		if((F.S==Greet&&Beat_<Dt)||(F.S==Look&&F.T<=Dt*1.5f)||(F.S==Do&&F.Day[F.Step].Act==Sell&&Beat_<Dt))UGSound(this,"folk_hello",Mid,F.S==Greet?.8f:.5f,F.Kind==Spring?1.3f:F.Kind==Shield?.8f:1.f);
		if(F.S==Do&&F.Day[F.Step].Act==Sweep&&FMath::Fmod(F.Clock,1.96f)<Dt)UGSound(this,"leaf_brush",F.P,.18f,1.5f);}
	if((F.S==Look||F.Kind==Grub)&&F.T>1&&d2<R+220&&Sp<60)if(auto*St=AStory::Get(GetWorld()))if(St->NoteT<=0&&St->SayT<=0){ // three of them remember
		if(F.Kind==Grub)St->Note("folk_warden",TEXT("That's the Warden. He's in charge of the lamps and he takes it very seriously."));
		else if(F.Name==TEXT("Tuppence"))St->Note("folk_tuppence",TEXT("Tuppence can tidy a whole street in a minute. I've messed it up twice to check."));
		else if(F.Name==TEXT("Grandmother Plate"))St->Note("folk_plate",TEXT("Grandmother Plate's knitting me a hat! I haven't got a head, but she says that's fine."));}
	auto Walk=[&](const FVector&G,float Vmax){FVector d=G-F.P;d.Z=0;const float l=d.Size();if(l<9)return true;FVector Dir=d/l;
		// round the sleeper, and never through the jelly
		for(auto&o:Folk)if(o.Kind==Grub){const FVector r=F.P-o.P;const float rl=r.Size2D();if(rl<75&&F.S!=Help&&FVector::DotProduct(Dir,-r)>0)Dir=(Dir+r.GetSafeNormal2D()*(75-rl)/30).GetSafeNormal2D();}
		if(d2<R+75&&FMath::Abs(D.Z)<R+40&&F.S!=Help){const FVector Jd=D.GetSafeNormal2D();if(FVector::DotProduct(Dir,Jd)>.1f){FVector Side=FVector::CrossProduct(FVector::UpVector,Jd);if(FVector::DotProduct(Side,Dir)<0)Side=-Side;Dir=(Side-Jd*.35f).GetSafeNormal2D();}}
		Speed=Vmax;F.P+=Dir*FMath::Min(Vmax*Dt,l);Face(FMath::RadiansToDegrees(FMath::Atan2(Dir.Y,Dir.X)),420);return false;};
	const float Own=(F.Kind==Louse?62:F.Kind==Shield?74:F.Kind==Spring?96:80)*(.9f+.02f*I)*(SmashT>0?1.25f:1.f);
	switch(F.S)
	{
	case Go:
		if(!F.Way.Num()){To(F,Do);break;}if(Walk(F.Way[0],Own)||F.T>14){if(F.T>14)F.P=FVector(F.Way[0].X,F.Way[0].Y,F.P.Z);F.Way.RemoveAt(0);F.T=0;}
		break;
	case Do:{const FStop&s=F.Day[F.Step];if(s.Act!=Tread)Face(s.Face,200);if(F.T>s.Dur&&F.Day.Num()>1)Next(F);
		if(s.Act==Play&&F.Kind==Spring){ // a hop with intent
			if(F.P.Z<=F.Ground+1&&F.V.Z<=0&&FMath::Fmod(F.Clock,1.1f)<Dt)F.V=FRotator(0,F.Clock*97,0).Vector()*60+FVector(0,0,260);}
		if(Sp<60&&d2<R+420&&F.Kind!=Grub&&F.Kind!=Spider&&s.Act!=Tread&&s.Act!=Sell&&F.T>2&&FMath::Fmod(F.Clock,7.f)<Dt)To(F,Look);
		break;}
	case Look:{Face(ToJ,260);const bool Child=F.Kind==Spring;
		if(F.Name==TEXT("Pip")&&d2>R+120&&d2<1100&&C.Z<F.P.Z+400)Walk(C-D.GetSafeNormal2D()*(R+60),Own*1.3f);
		else if(Child&&Sp<30&&d2<R+420&&F.T>2.5f){if(d2>R+38)Walk(C-D.GetSafeNormal2D()*(R+28),Own);else if(FMath::Fmod(F.Clock,.9f)<Dt){F.P.Z+=1;F.V=D.GetSafeNormal2D()*95+FVector(0,0,330+R);To(F,Ride);F.Ride=FVector(0,0,1);}}
		else if(d2<R+55)Walk(F.P-D.GetSafeNormal2D()*60,Own);
		if(F.T>(F.Name==TEXT("Pip")?7:3.5f)&&!(Child&&Sp<30&&d2<R+420)&&d2>R+10)Next(F);
		if(Child&&F.T>14)Next(F);break;}
	case Aside:To(F,Look);break;
	case Hide:{F.Curl=FMath::FInterpTo(F.Curl,1,Dt,12);const bool Big=SmashT>0;if(Big){if(F.T>6.f+I*.3f){To(F,Look);}}else if(F.T>2.2f&&(Sp<300||d2>R+600))To(F,Look);break;}
	case Help:{if(!Folk.IsValidIndex(F.Helps)||Folk[F.Helps].S!=Back){F.Helps=-1;To(F,Look);break;}const FVector O=Folk[F.Helps].P;const FVector Side=(F.P-O).GetSafeNormal2D();const float before=F.T;if(!Walk(O+Side*48,Own*1.5f))F.T=0;else Face(FMath::RadiansToDegrees(FMath::Atan2(O.Y-F.P.Y,O.X-F.P.X)),500);if(before>8){F.Helps=-1;To(F,Look);}break;}
	case Greet:{const float a=I*2.399f+F.Clock*.1f;const FVector G=C+FVector(FMath::Cos(a),FMath::Sin(a),0)*(R+75+(I%3)*38);
		if(Walk(G,Own*1.7f)){Face(ToJ,400);if(F.P.Z<=F.Ground+1&&FMath::Fmod(F.Clock,.8f+.03f*I)<Dt)F.V=FVector(0,0,150+10*(I%4));}
		if(GreetT<=0)To(F,Look);break;}
	case Ride:
	{
		const bool Child=F.Kind==Spring&&j->Size<1.85f;
		if(Child){F.V.Z-=980*Dt;F.P+=F.V*Dt;const float top=C.Z+R*.92f;if(F.V.Z<0&&F.P.Z<top&&FVector::Dist2D(F.P,C)<R*.9f){F.P.Z=top;F.V=FVector((C.X-F.P.X)*3,(C.Y-F.P.Y)*3,260+RR(0,90));UGSound(this,"leaf_brush",F.P,.3f,1.8f);Face(F.Clock*200,900);}
			if(Sp>90||F.T>9||F.P.Z<F.Ground){F.V=FVector(RR(-90,90),RR(-90,90),180);To(F,Flung);} return;}
		const FVector On=C+F.Ride*FVector(R,R,R*.95f);F.P=FMath::VInterpTo(F.P,On,Dt,FMath::Min(14.f,2+F.T*6));F.V=FVector::ZeroVector;Face(FMath::RadiansToDegrees(FMath::Atan2(F.Ride.Y,F.Ride.X)),200);
		if(Sp>330||j->Size<1.85f){To(F,Flung);F.V=JV*.5f+F.Ride*160+FVector(0,0,120);}return;
	}
	default:break;
	}
	if(F.S!=Hide)F.Curl=FMath::FInterpTo(F.Curl,0,Dt,4);
	if(F.Kind!=Grub&&Speed>20&&d2<650&&F.P.Z<=F.Ground+1&&FMath::Fmod(F.Clock,F.Kind==Louse?.21f:.3f)<Dt)UGSound(this,"folk_step",F.P,FMath::Clamp(Speed/160.f,.3f,.9f),F.Kind==Spring?1.3f:1.f);
	// gravity for hops and shoves; feet otherwise stay on whatever is under them
	if(F.V.Z!=0||F.P.Z>F.Ground+.5f){F.V.Z-=980*Dt;F.P+=F.V*Dt;if(F.P.Z<=F.Ground&&F.V.Z<0){F.P.Z=F.Ground;F.V=FVector::ZeroVector;}F.P.X=FMath::Clamp(F.P.X,420.,3380.);F.P.Y=FMath::Clamp(F.P.Y,-4080.,-2440.);}
	else F.P.Z=F.Ground;
	// nobody stands inside anybody
	for(int k=0;k<I;k++){auto&o=Folk[k];const FVector r=F.P-o.P;const float l=r.Size2D();if(l<34&&l>.1f&&FMath::Abs(r.Z)<30&&F.S!=Ride){const FVector push=r.GetSafeNormal2D()*(34-l)*.5f;F.P+=push;if(o.Kind!=Grub)o.P-=push;}}
	// the two numbers the gate asks about
	if(F.S==Go){F.Still=Speed>5?0:F.Still+Dt;MaxStill=FMath::Max(MaxStill,F.Still);}
	F.Wave=FMath::FInterpTo(F.Wave,F.S==Greet||F.S==Look||Watching?1:.25f,Dt,5);
}
// ---------------------------------------------------------------- bodies: every part is an instance, legs solved by two-bone reach
void AUGVillage::Body(int32 I,FFolk&F,float Dt)
{
	AJelly*j=J.Get();const float s=F.Sc,t=F.Clock;const EKind K=F.Kind;const FStop&St=F.Day[F.Step];const EAct Act=F.S==Do?St.Act:Rest;
	const float BodyH=K==Louse?11.f:K==Shield?15.f:K==Spring?15.f:K==Grub?0.f:25.f;
	const bool Moving=F.S==Go||F.S==Help;float bob=K==Grub?0:FMath::Sin(t*(Moving?17:2.4f))*(Moving?.7f:.35f);
	float Pitch=0,Roll=0,yaw=F.Yaw;FVector Base=F.P;
	if(F.S==Greet)Pitch=14+4*FMath::Sin(t*7);if(F.S==Look)Pitch=j->Size>3?38:10;
	if(Act==Sweep){yaw+=22*FMath::Sin(t*3.2f);Pitch=-8;}if(Act==Hang){Pitch=30+6*FMath::Sin(t*2.7f);}if(Act==Sit){Pitch=16;bob-=BodyH*.35f;}if(Act==Rest){bob-=BodyH*.5f;}
	if(Act==Gossip){Pitch=-6+4*FMath::Sin(t*5+I);yaw+=5*FMath::Sin(t*1.3f);}if(Act==Draw){Pitch=18+16*FMath::Sin(t*2);}if(Act==Bathe){bob-=4;Roll=12*FMath::Sin(t*6);}
	if(Act==Conduct){Pitch=18;yaw+=28*FMath::Sin(t*4);}if(Act==Sell&&FMath::Fmod(t,6.f)<1.6f){Pitch=-4;yaw-=38;} // points up at what is wanted
	if(F.Name==TEXT("Tuppence")&&Act==Sell&&FMath::Fmod(t,5.f)>3.9f){yaw+=55;Base+=FVector(-9,0,0);} // a look at the cap, a step away from it
	if(Act==Tread){ // inside the wheel, climbing for ever
		const bool Looking=FMath::Fmod(t,11.f)>9.4f||bJam;Base=W(TreadAt.X,TreadAt.Y,1.45f-1.16f);Base.Z+=2;yaw=Looking?FMath::Fmod(t,11.f)>10.2f?180:90:0;Pitch=Looking?22:8;}
	if(Act==Post&&Parcel.IsValid()){const bool Pushing=FMath::Fmod(t,5.f)<3;Pitch=Pushing?-14:22;if(Pushing)Base+=FRotator(0,yaw,0).Vector()*(4*FMath::Sin(t*13));}
	if(K==Grub){Base.Z=F.P.Z;Pitch=0;}
	const float Curl=F.Curl;const bool Air=F.S==Flung||F.S==Back||F.S==Rising;
	float H=BodyH*s+bob;if(K==Louse)H+=Curl*3;else H*=1-.6f*Curl;
	const FQuat Qy(FRotator(0,yaw,0));FQuat Q=Qy*FQuat(FRotator(Pitch*(1-Curl),0,Roll));
	if(F.Flip!=0){Q=Qy*FQuat(FVector::ForwardVector,F.Flip)*FQuat(FRotator(Pitch,0,0));if(K!=Grub)H=FMath::Lerp(H,9.f*s,FMath::Abs(FMath::Sin(F.Flip*.5f)));}
	const FVector C=Base+FVector(0,0,H);
	auto Put=[&](int i,const FVector&P,const FQuat&R,const FVector&Sc){Buf[i].Add(FTransform(R,P,Sc));};
	const int Bi=K==Louse?iLB:K==Shield?iSB:K==Spring?iPB:K==Grub?iGB:iRB;const int Hi=K==Louse?iLH:K==Shield?iSH:K==Spring?iPH:iGH;
	const float Breath=1+.05f*FMath::Sin(t*1.7f);
	const FVector Bs=K==Louse?FVector(s*(1-.34f*Curl),s*(1+.06f*Curl),s*(1+.75f*Curl)):K==Grub?FVector(s,s,s*Breath):FVector(s,s,s);
	Put(Bi,C,Q,Bs);
	const FVector Neck=K==Louse?FVector(29,0,0):K==Shield?FVector(24,0,3):K==Spring?FVector(10,0,2):K==Grub?FVector(19,-9,9):FVector(0,0,0);
	const float Nod=(Act==Gossip?9*FMath::Sin(t*4+I*2):Act==Snooze?-6+4*FMath::Sin(t*1.7f):Act==Measure?-12*FMath::Abs(FMath::Sin(t*2)):3*FMath::Sin(t*2.1f));
	const FQuat Qh=K==Grub?Q*FQuat(FRotator(Nod,-35,0)):Q*FQuat(FRotator(Nod,F.S==Look||F.S==Greet?0:14*FMath::Sin(t*.9f+I),0));
	const FVector Head=C+Q.RotateVector(Neck*s*(1-Curl*.5f));
	if(K!=Spider)Put(Hi,Head,Qh,FVector(s*(1-.6f*Curl)));
	if(F.Name==TEXT("Grandmother Plate")||F.Name==TEXT("Mrs Peg")||F.Name==TEXT("Old Tack"))Put(iCap,Head+Qh.RotateVector(FVector(4,0,6.5f)*s),Qh*FQuat(FRotator(-8,0,0)),FVector(s*(F.Name==TEXT("Grandmother Plate")?1.05f:.85f)*(1-Curl)));
	// feelers: always tasting the air; together when two gossip
	if(K!=Grub&&K!=Spider)for(int k=-1;k<=1;k+=2){const float w=F.Wave;const float ay=k*(Act==Gossip?9:34)+FMath::Sin(t*(3.1f+w*6)+k*2+I)*(8+22*w);const float ap=8+FMath::Sin(t*(4.3f+w*5)+k)*(6+16*w)+(Act==Gossip?10:0)-Curl*80;
		Put(iAnt,Head+Qh.RotateVector(FVector(9,k*5,4)*s),Qh*FQuat(FRotator(ap,ay,0)),FVector(s*(K==Louse?1.05f:K==Shield?1.2f:.75f)*(1-Curl)));}
	// legs
	const int Pairs=K==Louse?7:K==Spider?4:K==Grub?0:3;const float L1=(K==Louse?9:K==Shield?17:K==Spring?11:32)*s,L2=(K==Louse?10:K==Shield?20:K==Spring?13:42)*s;
	const FQuat Qg=F.Flip!=0||F.S==Ride?Q:Qy;const FVector Ground=F.S==Ride||Act==Tread?Base:FVector(Base.X,Base.Y,F.P.Z);
	for(int p=0;p<Pairs;p++)for(int sd=0;sd<2;sd++){const int n=p*2+sd;const float sg=sd?1.f:-1.f;const float u=Pairs>1?(float)p/(Pairs-1):.5f;
		FVector Hip,Rst;if(K==Louse){Hip=FVector(21-p*7,sg*9,-3);Rst=FVector(23-p*7.6f,sg*(20+2*FMath::Sin(u*3.14f)),0);}else if(K==Shield){Hip=FVector(11-p*9,sg*8,-3);Rst=FVector(26-p*24,sg*(30-4*(p==0)),0);}else if(K==Spring){Hip=FVector(8-p*7,sg*6,-5);Rst=FVector(18-p*17,sg*19,0);}else{Hip=FVector(14-p*5,sg*8,0);Rst=FVector(52-p*32,sg*(46+10*(p==1||p==2)),0);}
		const FVector Hw=C+Q.RotateVector(Hip*s);FVector Fw;
		if(Air){const float w=t*(F.S==Back?11:19)+n*1.9f;Fw=Hw+Q.RotateVector(FVector(FMath::Cos(w)*7,sg*(L1*.7f+FMath::Sin(w*.8f)*4),-(L1+L2)*.45f+FMath::Sin(w)*7));F.Foot[n]=Fw;F.Lift[n]=1;}
		else if(F.S==Ride||Curl>.5f){Fw=Hw+Q.RotateVector(FVector(0,sg*L1*.7f,-(Curl>.5f?3.f:L1*.55f)));F.Foot[n]=Fw;F.Lift[n]=1;}
		else{ // planted until it has been left behind, then lifted over in turn
			FVector Ideal=Ground+Qg.RotateVector(Rst*s);Ideal.Z=Ground.Z+1.2f;
			if(Act==Tread){const float ph=FMath::Frac(CogA*1.7f+p*.29f+sd*.5f);Ideal.X+=(ph<.7f?.35f-ph:ph*2.33f-1.98f)*12;Ideal.Z+=ph>.7f?5:0;F.Foot[n]=Ideal;F.Lift[n]=1;}
			const bool Wash=(Act==Hang||Act==Knit||Act==Draw||Act==Conduct||Act==Measure)&&p==0;
			if(Wash){Fw=Hw+Q.RotateVector(FVector(L1*.9f,sg*4,(Act==Hang||Act==Conduct?L1*.7f:-2)+FMath::Sin(t*(Act==Knit?14:5)+sd*3.14f)*4));F.Foot[n]=Fw;F.Lift[n]=1;}
			else{const float far_=FVector::Dist(F.Foot[n],Ideal);const float Th=(K==Spider?15:7)*s;
				if(F.Lift[n]>=1&&F.P.Z<=F.Ground+1&&FMath::Abs(F.Foot[n].Z-Ideal.Z)>2.5f)F.Foot[n].Z=GroundAt(F.Foot[n],F.P.Z)+1.2f;
				if(far_>70){F.Foot[n]=Ideal;F.Lift[n]=1;}
				else if(F.Lift[n]>=1&&far_>Th){bool Ok=true;for(int m=0;m<Pairs*2;m++)if(m!=n&&F.Lift[m]<.7f&&((m/2+m%2)%2)!=((p+sd)%2))Ok=false;if(Ok||far_>Th*2){F.From[n]=F.Foot[n];F.Lift[n]=0;FVector Land=Ideal+(Moving?FRotator(0,yaw,0).Vector()*Th*.7f:FVector::ZeroVector);Land.Z=GroundAt(Land,F.P.Z)+1.2f;F.To[n]=Land;}}
				if(F.Lift[n]<1){F.Lift[n]=FMath::Min(1.f,F.Lift[n]+Dt/(K==Spider?.16f:.085f));const float a=F.Lift[n];F.Foot[n]=FMath::Lerp(F.From[n],F.To[n],a)+FVector(0,0,FMath::Sin(a*UE_PI)*(K==Spider?9:4)*s);}
				Fw=F.Foot[n];}
		}
		// the knee goes up and out
		FVector Dv=Fw-Hw;float Len=Dv.Size();const float Mx=(L1+L2)*.995f;if(Len>Mx){Dv*=Mx/Len;Len=Mx;Fw=Hw+Dv;}Len=FMath::Max(Len,FMath::Abs(L1-L2)+.5f);const FVector Dir=Dv.GetSafeNormal();
		const float a=(L1*L1-L2*L2+Len*Len)/(2*Len);const float h=FMath::Sqrt(FMath::Max(0.f,L1*L1-a*a));FVector Out=Q.RotateVector(FVector(0,sg*.5f,1));Out=(Out-Dir*FVector::DotProduct(Out,Dir)).GetSafeNormal();
		const FVector Kn=Hw+Dir*a+Out*h;const float Th=(K==Spider?.30f:K==Spring?.17f:.21f)*s;
		Put(iLegA,Hw,FRotationMatrix::MakeFromXZ(Kn-Hw,FVector::UpVector).ToQuat(),FVector((Kn-Hw).Size()/100,Th,Th));
		Put(iLegB,Kn,FRotationMatrix::MakeFromXZ(Fw-Kn,FVector::UpVector).ToQuat(),FVector((Fw-Kn).Size()/100,Th,Th));
	}
	// a walker floats or sinks only if not one of its planted feet meets the ground: sampled against a fresh trace
	if(Moving&&Pairs&&F.P.Z<=F.Ground+1&&((int)(Clock*60)+I*5)%20==0){float Low=1e9;for(int n=0;n<Pairs*2;n++)if(F.Lift[n]>=1)Low=FMath::Min(Low,(float)FMath::Abs(F.Foot[n].Z-1.2f-GroundAt(F.Foot[n],F.Foot[n].Z)));if(Low<1e8){MaxFloat=FMath::Max(MaxFloat,Low);if(Low>3)UE_LOG(LogUG,Display,TEXT("bot: float %s %.1f at %.0f %.0f %.0f ground %.0f foot %.0f %.0f %.0f"),*F.Name,Low,F.P.X,F.P.Y,F.P.Z,F.Ground,F.Foot[0].X,F.Foot[0].Y,F.Foot[0].Z);}}
	// what they carry
	if(Act==Sweep)Put(iBroom,C+Q.RotateVector(FVector(26,8,6)*s),Q*FQuat(FRotator(12+14*FMath::Sin(t*5),0,10*FMath::Sin(t*5))),FVector(s*.95f));
	if(Act==Carry||(F.S==Go&&(F.Name==TEXT("Postman Crumb")||St.Act==Carry||St.Act==Draw)))Put(iSack,C+Q.RotateVector(FVector(-6,0,17+(K==Louse?1:4))*s),Q*FQuat(FRotator(0,0,6*FMath::Sin(t*13))),FVector(s*.95f));
	if(Act==Fish)Put(iRod,C+Q.RotateVector(FVector(16,6,8)*s),Q*FQuat(FRotator(FMath::Fmod(t,7.f)>6.3f?38:4*FMath::Sin(t*1.3f),0,0)),FVector(s));
}

void AUGVillage::Folks(float Dt)
{
	for(auto&b:Buf)b.Reset();
	for(int i=0;i<Folk.Num();i++)One(i,Folk[i],Dt);
	for(int i=0;i<Folk.Num();i++)Body(i,Folk[i],Dt);
	for(int k=0;k<Isms.Num();k++){auto*C=Isms[k].Get();if(!C)continue;const int have=C->GetInstanceCount(),want=Buf[k].Num();
		if(have==want){if(want)C->BatchUpdateInstancesTransforms(0,Buf[k],true,true,false);}else{C->ClearInstances();if(want)C->AddInstances(Buf[k],false,true);}}
}
// ---------------------------------------------------------------- the machine they run
void AUGVillage::Rope(int32&N,const FVector&A,const FVector&B,float Sag,int32 Segs,float Thick)
{
	FVector Pr=A;for(int i=1;i<=Segs&&N<Ropes.Num();i++){const float t=(float)i/Segs;const FVector P=FMath::Lerp(A,B,t)-FVector(0,0,Sag*4*t*(1-t));auto*C=Ropes[N++].Get();const FVector d=P-Pr;C->SetWorldTransform(FTransform(FRotationMatrix::MakeFromX(d).ToQuat(),Pr,FVector(d.Size()/100,Thick,Thick)));Pr=P;}
}
void AUGVillage::Machine(float Dt)
{
	AJelly*j=J.Get();const FVector C=j->Com();const float R=50*j->Size;
	// jammed if anything is in the teeth
	bool Jam=false;for(int i=0;i<6;i++){const FVector At=W(BoardX+CogT[i][0],BoardY+.34f,CogT[i][1]);const float rc=CogT[i][2]*100;if(FVector::Dist(C,At)<rc+R+9)Jam=true;for(auto&a:Loose)if(a.IsValid()&&!Gone(a.Get())){FVector O,E;a->GetActorBounds(true,O,E);if(FVector::Dist(O,At)<rc+FMath::Max3(E.X,E.Y,E.Z)*.7f)Jam=true;}}
	if(Jam&&!bJam){Jams++;UGSound(this,"frost_clink",W(BoardX,BoardY,1),1,.6f);if(auto*G=AGoo::Get(GetWorld()))G->Dust(W(BoardX,BoardY+.5f,1.2f),FVector(0,1,0),320,10,16);
		for(int i=0;i<Folk.Num();i++)if((Folk[i].Name==TEXT("Grandmother Plate")||Folk[i].Name==TEXT("Mrs Peg"))&&(Folk[i].S==Go||Folk[i].S==Do)){Route(Folk[i],FVector2D(BoardX-1+i*.8f,-32.8f));To(Folk[i],Go);}}
	if(!Jam&&bJam){UGSound(this,"valve_open",W(BoardX,BoardY,1),.7f,1.4f);}
	bJam=Jam;
	bool Walker=false;for(auto&F:Folk)if(F.Name==TEXT("Old Tack"))Walker=F.S==Do&&F.Day[F.Step].Act==Tread;
	const float Want=Jam?0.f:Walker?1.f:.28f;CogSpeed=FMath::FInterpTo(CogSpeed,Want,Dt,Jam?14.f:1.6f);CogA+=CogSpeed*Dt*1.5f;
	for(int i=0;i<Cogs.Num();i++){const float a=CogDir[i]*CogA*(.72f/CogT[i][2])+i*.21f+(Jam?FMath::Sin(Clock*41)*.018f:0.f);Cogs[i]->SetWorldRotation(FQuat(FVector::RightVector,a));}
	Treadle->SetWorldRotation(FQuat(FVector::RightVector,CogA*.8f));
	if(Cogs.Num()&&CogSpeed>.03f){UGVoiceLoop(this,"pulley_loop",GetUniqueID()+7001,Cogs[Cogs.Num()/2]->GetComponentLocation(),.30f*FMath::Min(1.f,CogSpeed),.62f+.25f*CogSpeed);if(Cloths.Num())UGVoiceLoop(this,"pulley_loop",GetUniqueID()+7002,Cloths[0]->GetComponentLocation(),.10f*FMath::Min(1.f,CogSpeed),1.45f);const float Tk=CogA*5.5f;if(FMath::Floor(Tk)!=FMath::Floor(Tk-CogSpeed*Dt*1.5f*5.5f))UGSound(this,"latch",Cogs[0]->GetComponentLocation(),.12f,1.2f);}
	int32 N=0;
	const FVector Th=W(TreadAt.X,TreadAt.Y+.72f,1.45f),C0=W(BoardX+CogT[0][0],BoardY+.5f,CogT[0][1]);
	Rope(N,Th+FVector(0,0,22),C0+FVector(0,0,30),Jam?14:3,4,.7f);Rope(N,Th-FVector(0,0,22),C0-FVector(0,0,30),Jam?26:6,4,.7f);
	// washing line: from the last wheel to the far post, the cloths ride it
	const FVector P1=W(14.9f,-36.9f,3.7f),P2=W(27.0f,-36.9f,3.7f);const float Lift_=j->Size>1.85f?170:0;
	Rope(N,W(BoardX+CogT[4][0],BoardY+.4f,CogT[4][1]+.6f),P1,4,3,.55f);
	const FVector L1=P1+FVector(0,20,0),L2=P2+FVector(0,20,0);Rope(N,L1,L2,42-Lift_*.2f,12,.55f);
	LineS+=CogSpeed*Dt*.055f;for(int i=0;i<Cloths.Num();i++){const float t=FMath::Frac(LineS+i*.2f+.03f);const float e=FMath::SmoothStep(0.f,.04f,t)*FMath::SmoothStep(0.f,.04f,1-t);const FVector P=FMath::Lerp(L1,L2,t)-FVector(0,0,(42-Lift_*.2f)*4*t*(1-t))+FVector(0,0,Lift_*FMath::Sin(t*UE_PI));
		const float Gust=FMath::Clamp((float)(1-FVector::Dist(C,P-FVector(0,0,50))/(R+170)),0.f,1.f);const float sw=FMath::Sin(Clock*(2.1f+i*.23f)+i*2)*(.07f+CogSpeed*.05f)+Gust*FMath::Clamp((float)j->Vel().Y*.0022f,-1.1f,1.1f);
		Cloths[i]->SetWorldTransform(FTransform(FQuat(FVector::ForwardVector,sw),P,FVector(FMath::Max(.01f,e))));}
	// bobbin lift
	LiftA+=CogSpeed*Dt*.55f;const float lz=.12f+3.1f*FMath::SmoothStep(.12f,.88f,.5f-.5f*FMath::Cos(LiftA));const FVector Pl=W(LiftAt.X,LiftAt.Y,lz);LiftV=(Pl.Z-Plate->GetComponentLocation().Z)/FMath::Max(Dt,.001f);Plate->SetWorldLocation(Pl);
	const FVector Reel=W(LiftAt.X,LiftAt.Y-.15f,4.6f);Rope(N,Reel,Pl+FVector(0,0,127),0,1,.5f);Rope(N,Reel+FVector(30,0,0),C0+FVector(0,0,60),8,4,.45f);
	// the well rope and its handle
	const FVector Reel2=W(WellAt.X+1.72f,WellAt.Y+.05f,1.85f),Hb=Handle->GetComponentLocation()+FVector(0,0,58);Rope(N,Reel2,Hb,FMath::Max(0.f,30-Pull*.1f),7,.8f);Rope(N,W(WellAt.X,WellAt.Y+.05f,2.2f),W(WellAt.X,WellAt.Y+.05f,WellState>=2?FMath::Lerp(.1f,1.5f,FMath::Clamp(Pull/320.f,0.f,1.f))+.45f:1.3f),0,1,.8f);
	// bunting strung from the lid
	while(N<Ropes.Num())Ropes[N++]->SetWorldScale3D(FVector(.0001f));
}
FVector AUGVillage::SurfaceVelocity(const FVector&P)const{if(Plate&&FVector::Dist2D(P,Plate->GetComponentLocation())<95&&FMath::Abs(P.Z-Plate->GetComponentLocation().Z-14)<30)return FVector(0,0,LiftV);return FVector::ZeroVector;}
void AUGVillage::Struck(const FVector&P,const FVector&V,float S,bool F)
{
	if(S>160)UGSound(this,"thud_wood",P,.4f);
}
bool AUGVillage::Gone(AActor*A)const{return !A||A->IsHidden();}
// ---------------------------------------------------------------- the town's things
void AUGVillage::Town(float Dt)
{
	AJelly*j=J.Get();const FVector C=j->Com(),JV=j->Vel();const float R=50*j->Size,Sp=JV.Size();
	if(Sp>230&&ScareGoal>90&&FVector::Dist2D(C,W(StallX[0],-34.7f))<R+95){ScareGoal=0;UGSound(this,"thud_metal",C,.6f,1.7f);for(auto&F:Folk)if(F.Name==TEXT("Tuppence")&&F.S!=Flung&&F.S!=Back){Frights++;F.Step=F.Day.Num()-1;Route(F,F.Day[F.Step].At);To(F,Go);}}
	// the firefly jar gives what the lamps need
	if(FVector::Dist(C,W(JarAt.X,JarAt.Y,.6f))<R+75&&!(j->Essence==EEssence::Glow&&j->EssenceTime>30)){j->Essence=EEssence::Glow;j->EssenceTime=40;UGSound(this,"essence_glow",C,1);if(auto*G=AGoo::Get(GetWorld()))G->Burst(W(JarAt.X,JarAt.Y,1.5f),FVector::UpVector,220,8,.4f,1.4f,FVector::ZeroVector);}
	for(int i=0;i<3;i++){auto*B=Bulbs[6+i].Get();const float a=Clock*(.7f+i*.31f)+i*2.1f;B->SetWorldLocation(W(JarAt.X,JarAt.Y,.55f+.25f*i)+FVector(FMath::Cos(a)*19,FMath::Sin(a*1.3f)*19,FMath::Sin(a*2.2f)*8));}
	LampsLit=0;for(int i=0;i<6;i++){const FVector At=W(LampAt[i][0],LampAt[i][1],.8f);
		if(!Lit[i]&&j->Essence==EEssence::Glow&&FVector::Dist2D(C,At)<R+165&&FMath::Abs(C.Z-At.Z)<R+200){Lit[i]=true;UGSound(this,"essence_glow",At,.8f,1.2f+i*.09f);if(auto*G=AGoo::Get(GetWorld()))G->Dust(Bulbs[i]->GetComponentLocation(),FVector::UpVector,180,5,10,FLinearColor(1,.7f,.3f));}
		LampsLit+=Lit[i];if(BulbMat[i])BulbMat[i]->SetScalarParameterValue("Glow",Lit[i]?1.f:bEvening?.55f:0.f);}
	if(LampsLit==6&&!bEvening){bEvening=true;Cheer(7);UGSound(this,"valve_open",W(19,-32,2),.8f);}
	const float Warm=bEvening?1.f:.0f;
	const float Li[4]={14000+26000*Warm+2000*LampsLit,11000+18000*Warm+(Lit[0]?6000:0),11000+18000*Warm+(Lit[4]?6000:0),30000-18000*Warm};
	for(int i=0;i<4;i++)Lights[i]->SetIntensity(FMath::FInterpTo(Lights[i]->Intensity,Li[i]*(1+.05f*FMath::Sin(Clock*(7+i*1.7f))*FMath::Sin(Clock*(13+i))),Dt,3));
	for(auto&m:WinMat)if(m)m->SetScalarParameterValue("Glow",Warm*.45f);
	// shutters
	Shut=FMath::FInterpTo(Shut,SmashT>0?1.f:0.f,Dt,9);for(int i=0;i<Shutters.Num();i++){const float open=(1-Shut)*155;Shutters[i]->SetWorldRotation(FRotator(0,i%2?180-open:open,0));}
	// clock: stopped at ten past four until water comes back
	if(WellState>=3)ClockT+=Dt;HandM->SetWorldRotation(FQuat(FVector::RightVector,FMath::Fmod(ClockT/3600.f,1.f)*2*UE_PI));HandH->SetWorldRotation(FQuat(FVector::RightVector,FMath::Fmod(ClockT/43200.f,1.f)*2*UE_PI));
	// band
	if(bEvening||GreetT>0){BarrelA+=Dt*1.3f;BarrelBeat-=Dt;if(BarrelBeat<=0){static const int Tune[]={1,3,5,3,6,5,2,4,1,5,3,6};static int k=0;BarrelBeat=.38f;UGSound(this,FString::Printf(TEXT("dew_%d"),Tune[k++%12]),W(BandAt.X,BandAt.Y,1.5f),.45f,.8f);}}
	Barrel->SetWorldRotation(FQuat(FVector::ForwardVector,BarrelA));
	// the water wheel, fed by the fall or by the well
	{auto*Wt=AWet::Get(GetWorld());const float in=Wt?Wt->At(W(36.6f,-28.9f,3.3f)):0;WaterT=FMath::Max(0.f,WaterT-Dt);WheelA+=Dt*(.12f+in*3+(WaterT>0?1.6f:0));Wheel->SetWorldRotation(FQuat(FVector::RightVector,-WheelA));const float Wv=FMath::Min(1.f,in*.8f+(WaterT>0?.6f:0.f));if(Wv>.05f)UGVoiceLoop(this,"water_run_loop",GetUniqueID()+7003,Wheel->GetComponentLocation(),.35f*Wv,1.25f);}
	// the brush gate: scrubs off what you picked up
	{const bool In_=FMath::Abs(C.X-ArchAt.X*100)<300&&FMath::Abs(C.Y-ArchAt.Y*100)<R+45&&C.Z<-2770+450;Spin=FMath::FInterpTo(Spin,In_?17.f:.6f,Dt,4);const float open=FMath::Clamp((j->Size-1.3f)*.9f,0.f,2.f);
		for(int s=0;s<2;s++){auto*B=Brushes[s].Get();B->SetWorldLocationAndRotation(W(ArchAt.X+(s?1:-1)*(2.2f+open*.35f),ArchAt.Y,2.15f+open*1.2f),FQuat(FVector::UpVector,(s?1:-1)*Clock*Spin));}
		if(In_&&FMath::Fmod(Clock,.11f)<Dt){if(auto*G=AGoo::Get(GetWorld())){const float side=FMath::RandBool()?1.f:-1.f;const FVector At=C+FVector(side*R*.9f,0,RR(-10,35));G->Dust(At,FVector(side,0,.4f),260,4,11);G->Burst(At,FVector(side,0,.3f),200,2,.4f,1.3f,FVector(0,JV.Y*.4f,0));}if(auto*Wt=AWet::Get(GetWorld()))Wt->Wipe(C,R+60,1);if(FMath::Fmod(Clock,.45f)<.12f)UGSound(this,"leaf_brush",C,.6f);}}
	// bounce court
	{const FVector Dc=W(DrumAt.X,DrumAt.Y,1.3f);DrumCool-=Dt;const float over=FVector::Dist2D(C,Dc);const float Rs=FMath::Max(1.f,j->Size*.8f);
		if(DrumCool<0&&over<160+R*.35f&&C.Z-R*.95f<Dc.Z+22&&C.Z>Dc.Z&&JV.Z<60)
		{
			DrumCool=.45f;const bool Trying=j->In.Move.Size()>.2f||j->In.Jump;IdleBounce=Trying?0:IdleBounce+1;if(IdleBounce>3){DrumCool=1.2f;}else{const float h=RingZ+R*.7f+70;const float Vz=FMath::Sqrt(2*980*h);FVector Nv(0,0,Vz);
			const FVector2D M=j->In.Move;if(M.Size()>.2f){const FRotationMatrix Y(FRotator(0,j->View.X,0));const FVector w=Y.GetScaledAxis(EAxis::X)*M.X+Y.GetScaledAxis(EAxis::Y)*M.Y;Nv+=w*330;}else{FVector Pc=(Dc-C);Pc.Z=0;Nv+=Pc*1.1f;}
			j->Kick(Nv-JV);UGSound(this,"launch",C,.9f,1.25f);if(auto*G=AGoo::Get(GetWorld()))G->Dust(Dc,FVector::UpVector,500,12,20);}
		}
		if(over>260+R)IdleBounce=0;
		RingZ=FMath::FInterpTo(RingZ,RingGoal,Dt,2.2f);const FVector Rc=Dc+FVector(0,0,RingZ);
		static float LastZ=0;if((LastZ-Rc.Z)*(C.Z-Rc.Z)<0&&FVector::Dist2D(C,Rc)<135*Rs){Rings++;RingGoal=380+140*(Rings%4);Prize(Rc,3+Rings%4);if(auto*St=AStory::Get(GetWorld())){if(Rings==1)St->Say(TEXT("THROUGH THE HOOP!"),TEXT("Dewdrops! And it goes HIGHER every time! Again, again!"),4);else if(Rings==4)St->Say(TEXT("HOOP CHAMPION!"),TEXT("Four times! Everybody saw that, right? RIGHT?"),4);}UGSound(this,"bloom",Rc,.9f,1+.12f*(Rings%4));
			if(auto*G=AGoo::Get(GetWorld()))G->Dust(Rc,FVector::UpVector,520,22,18,FLinearColor(.85f,.8f,.68f));if(auto*Lt=ALitter::Get(GetWorld()))for(int k=0;k<9;k++){const float a=k*.7f;Lt->Add(3+k%3,FTransform(FQuat(FVector::ForwardVector,a),Rc+FVector(FMath::Cos(a)*130,FMath::Sin(a)*130,0),FVector(.4f)),FVector(FMath::Cos(a)*90,FMath::Sin(a)*90,RR(40,140)),FMath::VRand()*5);}
			for(auto&F:Folk)if(F.Kind!=Grub&&(F.S==Look||F.S==Do||F.S==Go)&&FVector::Dist2D(F.P,Dc)<900){F.V=FVector(0,0,RR(220,340));F.P.Z+=1;}}
		LastZ=C.Z;Ring->SetWorldTransform(FTransform(FQuat(FVector::UpVector,Clock*.3f)*FQuat(FVector::ForwardVector,.05f*FMath::Sin(Clock*1.7f)),Rc,FVector(Rs)));}
	// the home: rest in it and the hour turns
	{const FVector H=W(HomeAt.X,HomeAt.Y,.5f);const bool In_=FVector::Dist2D(C,H)<170&&Sp<30&&j->In.Move.Size()<.1f;HomeIdle=In_?HomeIdle+Dt:0;
		if(HomeIdle>3.5f){HomeIdle=-25;Sleeps++;bEvening=!bEvening;if(!bEvening)for(bool&l:Lit)l=false;ClockT+=3600*4;UGSound(this,"reform",C,1,.6f);for(auto&F:Folk)if(F.Kind!=Grub&&(F.S==Go||F.S==Do||F.S==Look)){F.Way.Reset();Next(F);}}
		if(HomeIdle>1&&FMath::Fmod(Clock,.7f)<Dt)if(auto*G=AGoo::Get(GetWorld()))G->Dust(C+FVector(0,0,R),FVector::UpVector,90,3,13,FLinearColor(.9f,.85f,.7f));}
	// two eyes in the hole: curious from far off, gone when you come close, blinking
	{const float d=FVector::Dist2D(C,W(4.1f,-38.6f));const bool Out=d>330&&d<1700&&FMath::Fmod(Clock,4.3f)>.14f;for(auto&E:Eyes)E->SetVisibility(Out);}
	// the cap she sells and cannot look at
	ScareYaw=FMath::FInterpTo(ScareYaw,ScareGoal,Dt,6);Scare->SetWorldRotation(FRotator(0,ScareYaw,-78));
	if(ScareGoal<90)for(auto&F:Folk)if(F.Name==TEXT("Tuppence")&&F.S==Do&&F.Day[F.Step].Act==Sit&&F.T>5){ScareGoal=180;}
	// Grandmother measures with her thread; the jelly too, if it lets her
	bool Th=false;for(auto&F:Folk)if(F.Name==TEXT("Grandmother Plate")&&(F.S==Do||F.S==Look)){const bool Me=F.S==Look&&FVector::Dist2D(F.P,C)<R+170&&Sp<60;if(Me||(F.S==Do&&F.Day[F.Step].Act==Measure)){const FVector A=F.P+FRotator(0,F.Yaw,0).Vector()*34+FVector(0,0,16);const FVector B=Me?C+FVector(0,0,R*(.9f+.06f*FMath::Sin(Clock*3))):A+FRotator(0,F.Yaw,0).Vector()*(40+22*FMath::Sin(F.T*1.4f))+FVector(0,0,-12);const FVector d=B-A;Thread->SetWorldTransform(FTransform(FRotationMatrix::MakeFromX(d).ToQuat(),A,FVector(d.Size()/100,.3f,.3f)));Th=true;}}
	if(!Th)Thread->SetWorldScale3D(FVector(.0001f));
	// looking up in awe, and petals
	if(j->Size>3.4f&&SmashT<=0){PetalT-=Dt;if(PetalT<0&&Sp<300){PetalT=.22f;int k=FMath::RandHelper(Folk.Num());auto&F=Folk[k];if((F.S==Look||F.S==Greet||F.S==Do)&&FVector::Dist2D(F.P,C)<900){if(F.S==Do)To(F,Look);if(auto*Lt=ALitter::Get(GetWorld()))Lt->Add(3+k%3,FTransform(FQuat(FMath::VRand(),1),F.P+FVector(0,0,40),FVector(.55f)),(C-F.P).GetSafeNormal2D()*140+FVector(0,0,RR(520,700)),FMath::VRand()*6);}}}
}
void AUGVillage::Things(float Dt)
{
	AJelly*j=J.Get();const FVector C=j->Com();const float R=50*j->Size;
	auto Root=[](AActor*A){return A?Cast<UStaticMeshComponent>(A->GetRootComponent()):nullptr;};
	// small things go back where they live once nobody is watching
	if((TidyT-=Dt)<=0){TidyT=1;for(int i=0;i<Loose.Num();i++){AActor*A=Loose[i].Get();if(!A||!Homes.IsValidIndex(i))continue;auto*M=Root(A);if(!M||!M->IsSimulatingPhysics())continue;const FVector At=A->GetActorLocation();if(FVector::Dist(At,Homes[i].GetLocation())>130&&FVector::Dist(C,At)>1100&&FVector::Dist(C,Homes[i].GetLocation())>1100){M->SetPhysicsLinearVelocity(FVector::ZeroVector);M->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);A->SetActorLocationAndRotation(Homes[i].GetLocation()+FVector(0,0,4),Homes[i].GetRotation(),false,nullptr,ETeleportType::TeleportPhysics);M->WakeRigidBody();Tidied++;}}}
	// anything thrown hard knocks people down
	if(FMath::Fmod(Clock,.08f)<Dt)for(auto&a:Loose){auto*M=Root(a.Get());if(!M||!M->IsSimulatingPhysics()||!M->RigidBodyIsAwake())continue;const FVector V=M->GetPhysicsLinearVelocity();if(V.Size()<230)continue;const FVector O=a->GetActorLocation();for(int i=0;i<Folk.Num();i++)if(FVector::Dist(Folk[i].P+FVector(0,0,18),O)<60&&Folk[i].S!=Flung&&Folk[i].S!=Back)Fling(i,V*.7f+FVector(0,0,220));}
	// ---- the well
	if(auto*B=Bucket.Get()){auto*M=Root(B);const FVector Wc=W(WellAt.X,WellAt.Y,0);
		if(WellState==0&&M&&FVector::Dist2D(B->GetActorLocation(),Wc)<158){WellState=1;BucketT=0;M->SetSimulatePhysics(false);M->SetCollisionEnabled(ECollisionEnabled::NoCollision);{const int k=Loose.Find(B);if(Homes.IsValidIndex(k))Homes.RemoveAt(k);if(k>=0)Loose.RemoveAt(k);}UGSound(this,"thud_metal",Wc,.8f);}
		if(WellState==1){BucketT+=Dt/1.1f;const float t=FMath::Min(1.f,BucketT);FVector P=FMath::Lerp(B->GetActorLocation(),Wc+FVector(0,0,45),FMath::Min(1.f,Dt*7));P.Z+=FMath::Cos(t*UE_PI)*160*Dt;if(t>.55f)P=FMath::Lerp(P,Wc+FVector(0,0,-95),(t-.55f)*.35f);B->SetActorLocationAndRotation(P,FMath::RInterpTo(B->GetActorRotation(),FRotator(0,20,0),Dt,6));
			if(BucketT>=1){WellState=2;UGSound(this,"splat_soft",Wc,1,.7f);if(auto*G=AGoo::Get(GetWorld()))G->Burst(Wc+FVector(0,0,20),FVector::UpVector,330,24,.5f,2.f,FVector::ZeroVector);}}
		const float f=FMath::Clamp(Pull/320.f,0.f,1.f);
		if(WellState==2)B->SetActorLocationAndRotation(Wc+FVector(0,0,-95+f*200),FRotator(0,20,5*FMath::Sin(Clock*5)*f));
		if(WellState==3)B->SetActorLocationAndRotation(Wc+FVector(0,0,115+6*FMath::Sin(Clock*2)),FRotator(0,20,4*FMath::Sin(Clock*1.7f)));
	}
	// ---- the handle: catch it and back away
	{const FVector Home=W(17.9f,-33.45f,Top);FVector H=Handle->GetComponentLocation();const bool Near=FVector::Dist(C,H+FVector(0,0,30))<R+75;
		if(!bGrab&&j->In.Catch&&Near&&WellState<3){bGrab=true;UGSound(this,"grab",H,.8f);}if(bGrab&&!j->In.Catch)bGrab=false;
		if(bGrab){const FVector Anchor=Home;FVector Aw=(C-Anchor).GetSafeNormal2D();H=C-Aw*(R+22);H.Z=FMath::Max((float)Home.Z,(float)(C.Z-R*.5f));const float d=FVector::Dist2D(C,W(WellAt.X+1.72f,WellAt.Y,0));Pull=FMath::Max(0.f,d-FVector::Dist2D(Home,W(WellAt.X+1.72f,WellAt.Y,0))-R*.5f);
			const float f=FMath::Clamp(Pull/320.f,0.f,1.f);if(WellState==2){const FVector T=(Anchor-C).GetSafeNormal2D()*(260*f)*Dt;j->Body.Impulse(Gel::V3((float)T.X,(float)T.Y,0));if(f>=1){WellState=3;bGrab=false;WaterT=20;const FVector Wc=W(WellAt.X,WellAt.Y,1.4f);UGSound(this,"fountain_burst",Wc,1);if(auto*G=AGoo::Get(GetWorld()))G->Burst(Wc,FVector::UpVector,420,46,.6f,2.4f,FVector::ZeroVector);
						if(auto*Wt=AWet::Get(GetWorld()))Wt->Pour(Wc+FVector(0,60,30),FVector(0,130,150),40,4);
						if(j->Size<1.6f){auto*Dw=GetWorld()->SpawnActorDeferred<ADew>(ADew::StaticClass(),FTransform::Identity);if(Dw){for(int k=0;k<7;k++){const FVector P=W(WellAt.X-.9f+k*.3f,WellAt.Y+1.35f+.22f*(k%2),.2f);Dw->Drops.Add(FVector4(P.X,P.Y,P.Z,13+2*(k%3)));}Dw->FinishSpawning(FTransform::Identity);}}
						Cheer(8);for(auto&F:Folk)if(F.Name==TEXT("Mrs Peg")){Route(F,FVector2D(WellAt.X+.4f,-33.5f));}}}
			if(Pull>620)bGrab=false;}
		else{Pull=FMath::FInterpTo(Pull,0,Dt,3);H=FMath::VInterpTo(H,Home+FVector(0,0,WellState==2?FMath::Abs(FMath::Sin(Clock*2.6f))*14:0),Dt,6);}
		Handle->SetWorldLocationAndRotation(H,FRotator(0,90,0));}
	// ---- the puddles: standing water in the wood itself, and yes, you can drink them
	if((SoakT-=Dt)<0){SoakT=.5f;if(auto*Wt=AWet::Get(GetWorld())){static const FVector4 Pd[]={FVector4(27.6f,-30.7f,0,105),FVector4(28.5f,-30.2f,0,70),FVector4(13.4f,-32.4f,0,105),FVector4(12.7f,-31.7f,0,70),FVector4(29.6f,-28.4f,0,120)};for(auto&q:Pd){const FVector P=W((float)q.X,(float)q.Y,.12f);const float a=Wt->At(P);if(a<.85f)Wt->Add(P,(float)q.W,.85f-a);}}
		if(j&&j->SizeGoal<1.14f)for(auto&q:Puddles)if(FVector::Dist2D(j->Com(),W(q.X,q.Y))<130&&FMath::Abs(j->Com().Z-W(q.X,q.Y,.5f).Z)<120){j->SizeGoal=FMath::Min(1.14f,j->SizeGoal+.035f);UGSound(this,FString::Printf(TEXT("dew_%d"),FMath::RandRange(1,4)),j->Com(),.5f,.8f);if(auto*S=AStory::Get(GetWorld()))if(S->SayT<=0)S->Note(TEXT("sip"),TEXT("Slurrrp! I can just drink this? Free Pip!"));}}
	// ---- the parcel
	if(auto*A=Parcel.Get())if(!A->IsHidden()){const FVector P=A->GetActorLocation();bool Wet_=false;for(auto&q:Puddles)Wet_|=FVector::Dist2D(P,W(q.X,q.Y))<118&&P.Z<-2700;
		if(Wet_){const float s=A->GetActorScale3D().X-Dt*.14f*ParcelSize;A->SetActorScale3D(FVector(s));if(FMath::Fmod(Clock,.25f)<Dt){if(auto*G=AGoo::Get(GetWorld()))G->Dust(P,FVector::UpVector,110,3,9,FLinearColor(.95f,.93f,.88f));UGSound(this,"salt_fizz",P,.35f);}
			if(s<ParcelSize*.45f){if(auto*M=Root(A)){M->SetPhysicsLinearVelocity(FVector::ZeroVector);A->SetActorScale3D(FVector(ParcelSize));A->SetActorLocationAndRotation(ParcelHome+FVector(0,0,30),FRotator::ZeroRotator,false,nullptr,ETeleportType::TeleportPhysics);M->WakeRigidBody();}}}
		if(FVector::Dist2D(P,W(PostAt.X,PostAt.Y))<125){Delivered++;Prize(P,10);if(auto*St=AStory::Get(GetWorld()))St->Say(TEXT("SPECIAL DELIVERY!"),TEXT("One slightly slimy parcel! They paid me in dew."),4.5f);A->SetActorHiddenInGame(true);A->SetActorEnableCollision(false);UGSound(this,"bloom",P,1);if(auto*G=AGoo::Get(GetWorld()))G->Dust(P,FVector::UpVector,330,18,20,FLinearColor(1,.9f,.7f));Cheer(7);
			Gifts.Add(Mk(TEXT("SM_V_BeadB"),W(HomeAt.X-1.2f,HomeAt.Y+.3f,.1f),FRotator::ZeroRotator,.9f));}}
	// ---- Pip works out what things here are for
	if(auto*St=AStory::Get(GetWorld()))if(St->SayT<=0&&St->NoteT<=0&&j->Size<2.6f&&C.Z<-2400)
	{
		for(int i=0;i<3;i++)if(!Traded[i]&&FVector::Dist2D(C,W(StallX[i],-33.62f))<230)St->Note(TEXT("v_shop"),TEXT("Ooh, a shop! There's a picture of what they want. I'll hold E to gobble one up, then CLICK to spit it on the counter."));
		if(!Rings&&FVector::Dist2D(C,W(DrumAt.X,DrumAt.Y))<420)St->Note(TEXT("v_hoop"),TEXT("A trampoline with a flower hoop over it! I bet I can jump right through the middle."));
		if(auto*A=Parcel.Get())if(!A->IsHidden()&&FVector::Dist(C,A->GetActorLocation())<260)St->Note(TEXT("v_parcel"),TEXT("Somebody's parcel! I could carry it to the little post box. Mustn't get it wet!"));
	}
	// ---- the market: what is set on the counter is weighed against the picture
	for(int i=0;i<3;i++){const FVector Tr=W(StallX[i],-33.62f,.09f);const TCHAR*WantM[3]={TEXT("SM_V_Bead"),TEXT("SM_Marble"),TEXT("SM_Cork")};
		for(int k=Loose.Num()-1;k>=0;k--){AActor*A=Loose[k].Get();auto*M=Root(A);if(!M||!M->GetStaticMesh())continue;FVector O,E;A->GetActorBounds(true,O,E);if(FVector::Dist2D(O,Tr)>70||O.Z-E.Z>Tr.Z+32||(M->IsSimulatingPhysics()&&M->GetPhysicsLinearVelocity().Size()>170))continue;
			const bool Right=M->GetStaticMesh()->GetName()==WantM[i];
			if(!Right){ // shake of the head, and it is pushed back
				if(M->IsSimulatingPhysics())M->AddImpulse(FVector(RR(-60,60),170,150),NAME_None,true);UGSound(this,"ui_back",Tr,.6f,.7f);for(auto&F:Folk)if(F.S==Do&&F.Day[F.Step].Act==Sell&&FMath::Abs(F.P.X-StallX[i]*100)<120)F.Flip=.01f,F.V=FVector(0,0,190),F.Flip=0;continue;}
			Traded[i]++;Trades++;Prize(Tr+FVector(0,120,40),8);if(auto*St=AStory::Get(GetWorld()))if(Trades<=3)St->Say(TEXT("SOLD!"),Trades==1?TEXT("That's what they wanted! And I got something back for my house!"):Trades==2?TEXT("I'm basically a shopkeeper now."):TEXT("Everybody's sorted! Best customer they've ever had."),4);M->SetSimulatePhysics(false);M->SetCollisionEnabled(ECollisionEnabled::NoCollision);A->SetActorLocationAndRotation(W(StallX[i]-.5f+.34f*(Traded[i]-1),-35.28f,1.68f),FRotator::ZeroRotator);Loose.RemoveAt(k);if(Homes.IsValidIndex(k))Homes.RemoveAt(k);UGSound(this,"cork_pop",Tr,1);
			const TCHAR*Give[3]={TEXT("SM_V_Top"),TEXT("SM_V_Bell"),TEXT("SM_V_Bottle")};auto*G_=Mk(Give[i],W(HomeAt.X+(i-1)*.76f,HomeAt.Y+1.45f,.96f),FRotator::ZeroRotator,i==2?.42f:.85f);Gifts.Add(G_);
			if(auto*G=AGoo::Get(GetWorld())){G->Dust(Tr,FVector::UpVector,260,12,14,FLinearColor(1,.85f,.55f));G->Dust(G_->GetComponentLocation(),FVector::UpVector,240,12,12,FLinearColor(1,.85f,.55f));}
			if(i==2){j->Essence=EEssence::Glow;j->EssenceTime=30;}Cheer(5);}}
}
// a job well done is paid in dew
void AUGVillage::Prize(const FVector&P,int32 N){if(auto*S=AStory::Get(GetWorld()))if(S->Dew)for(int i=0;i<N;i++)S->Dew->Spill(P+FVector(0,0,30),FVector(FMath::FRandRange(-190.f,190.f),FMath::FRandRange(-190.f,190.f),FMath::FRandRange(260.f,460.f)),13,.7f);}
void AUGVillage::Tick(float Dt)
{
	Super::Tick(Dt);if(!J.IsValid())J=Cast<AJelly>(UGameplayStatics::GetPlayerPawn(this,0));if(!J.IsValid())return;
	const FVector C=J->Com();const float Far=FVector(FMath::Max3(400-C.X,0.,C.X-3600),FMath::Max3(-4300-C.Y,0.,C.Y+2500),FMath::Max(0.,C.Z-(-2500))).Size();
	if(!bSetup){if(GetWorld()->GetTimeSeconds()<.2f)return;Setup();}
	if(FlyT>=0) // the camera walks round the town for the reel
	{
		static const float K[][7]={{19,-12,-16,19,-34,-26,56},{37,-21,-19.5f,27,-34,-26,54},{32,-28.8f,-24.6f,23,-34,-26.4f,56},{22,-29.2f,-25,20,-34.4f,-26.6f,52},{13,-28.6f,-23.8f,10,-34,-25.8f,55},{6.6f,-31.6f,-25.7f,20,-31.8f,-26.8f,70},{8,-24,-21,20,-35,-26,56},{19,-15,-17,19,-36,-25,54}};
		const int N=UE_ARRAY_COUNT(K);FlyT+=Dt;const float u=FMath::Clamp(FlyT/FlyLen,0.f,.9999f)*(N-1);const int i=(int)u;const float t=u-i;
		auto P=[&](int k,int o){k=FMath::Clamp(k,0,N-1);return FVector(K[k][o],K[k][o+1],K[k][o+2])*100;};auto Sp=[&](int o){const FVector a=P(i-1,o),b=P(i,o),c=P(i+1,o),d=P(i+2,o);return b+(c-a)*.5f*t+(a*2-b*5+c*4-d)*.5f*t*t+((b-c)*3+d-a)*.5f*t*t*t;};
		const FVector At=Sp(0),Lk=Sp(3);J->bFree=true;J->FreeP=At;J->FreeR=(Lk-At).Rotation();J->FreeFov=FMath::Lerp(K[i][6],K[FMath::Min(i+1,N-1)][6],t);J->FreeFocus=FVector::Dist(At,Lk);if(FlyT>FlyLen){FlyT=-1;J->bFree=false;}
	}
	// the script's compass: turns the view the way a mouse would, the keys still do the moving
	if(bFace){const FVector2D d=FaceAt-FVector2D(C.X,C.Y);if(d.Size()>FaceR*.6f)J->View.X=FMath::RadiansToDegrees(FMath::Atan2(d.Y,d.X));}
	if(Far>3500)return;
	const double t0=FPlatformTime::Seconds();Dt=FMath::Min(Dt,.033f);Clock+=Dt;SmashT=FMath::Max(0.f,SmashT-Dt);GreetT=FMath::Max(0.f,GreetT-Dt);GreetCool-=Dt;RamT-=Dt;if(RamT<=0)Rams=0;
	Machine(Dt);Town(Dt);Things(Dt);Folks(Dt);
	const float ms=(FPlatformTime::Seconds()-t0)*1000;if(Clock>3){MsSum+=ms;MsN++;MsWorst=FMath::Max(MsWorst,ms);}
}
bool AUGVillage::Arrived()const{return J.IsValid()&&FVector2D::Distance(FaceAt,FVector2D(J->Com().X,J->Com().Y))<FaceR;}
bool AUGVillage::Glowing()const{return J.IsValid()&&J->Essence==EEssence::Glow;}
void AUGVillage::SetShown(bool b){SetActorHiddenInGame(!b);for(TActorIterator<AStaticMeshActor>It(GetWorld());It;++It)if(It->ActorHasTag("V.Set"))It->SetActorHiddenInGame(!b);for(auto&a:Loose)if(a.IsValid())a->SetActorHiddenInGame(!b);}

// ---------------------------------------------------------------- what the bot may read
static AUGVillage* TheVillage(const UWorld*Wd){for(TActorIterator<AUGVillage>It(const_cast<UWorld*>(Wd));It;++It)return *It;return nullptr;}
#define VREAD(Name,Expr) static FBotRead R_##Name(TEXT(#Name),[](const UWorld*Wd)->double{auto*V=TheVillage(Wd);return V?(double)(Expr):-999.;});
VREAD(village_tidied,V->Tidied) VREAD(village_folk,V->Folk.Num()) VREAD(village_float,V->MaxFloat) VREAD(village_still,V->MaxStill) VREAD(village_well,V->WellState) VREAD(village_lamps,V->LampsLit) VREAD(village_rings,V->Rings)
VREAD(village_knocks,V->Knocks) VREAD(village_rescues,V->Rescues) VREAD(village_frights,V->Frights) VREAD(village_greets,V->Greets) VREAD(village_nudges,V->Nudges) VREAD(village_jams,V->Jams) VREAD(village_cogs,V->CogSpeed) VREAD(village_trades,V->Trades) VREAD(village_sleeps,V->Sleeps) VREAD(village_post,V->Delivered)
VREAD(village_arrived,V->Arrived()) VREAD(village_glow,V->Glowing()) VREAD(village_floatok,V->MaxFloat<=3) VREAD(village_stillok,V->MaxStill<=2) VREAD(village_msok,V->MsN&&V->MsSum/V->MsN<0.4)
VREAD(village_ms,V->MsN?V->MsSum/V->MsN:0) VREAD(village_msworst,V->MsWorst) VREAD(village_evening,V->bEvening)
static FBotWord W_hide(TEXT("village_hide"),[](UWorld*Wd,const TArray<FString>&A){if(auto*V=TheVillage(Wd))V->SetShown(!(A.Num()&&A[0]==TEXT("1")));});
// put the camera beside a neighbour: village_spy <n> [distance] [yaw]
static FBotWord W_spy(TEXT("village_spy"),[](UWorld*Wd,const TArray<FString>&A){auto*V=TheVillage(Wd);auto*J=Cast<AJelly>(UGameplayStatics::GetPlayerPawn(Wd,0));if(!V||!J||!A.Num())return;const int i=FCString::Atoi(*A[0]);if(!V->Folk.IsValidIndex(i))return;auto&F=V->Folk[i];const float d=A.Num()>1?FCString::Atof(*A[1]):170,y=A.Num()>2?FCString::Atof(*A[2]):70;
	const FVector T=F.P+FVector(0,0,18);J->bFree=true;J->FreeP=T+FRotator(24,y,0).Vector()*d;J->FreeR=(T-J->FreeP).Rotation();J->FreeFov=40;J->FreeFocus=d;});
// sets a scene only: stands the jelly a short run from a neighbour who is out on the boards, facing them
static FBotWord W_aim(TEXT("village_aim"),[](UWorld*Wd,const TArray<FString>&A){auto*V=TheVillage(Wd);auto*J=Cast<AJelly>(UGameplayStatics::GetPlayerPawn(Wd,0));if(!V||!J)return;const float d=A.Num()?FCString::Atof(*A[0]):260;
	int Best=-1;float Bs=-1e9;for(int i=0;i<V->Folk.Num();i++){auto&F=V->Folk[i];if(F.Kind==AUGVillage::Grub||(F.S!=AUGVillage::Do&&F.S!=AUGVillage::Go&&F.S!=AUGVillage::Look)||F.P.Y<-3320||F.P.Y>-2930||F.P.X>3000)continue;const float sc=(F.S==AUGVillage::Do?500:0)-FMath::Abs(F.P.Y+3150);if(sc>Bs){Bs=sc;Best=i;}}
	if(Best<0)return;const FVector P=V->Folk[Best].P;J->Place(FVector(P.X+d,P.Y,P.Z+55*J->Size));J->View=FVector2D(180,-18);UE_LOG(LogUG,Display,TEXT("bot: aim at %s %.0f %.0f"),*V->Folk[Best].Name,P.X,P.Y);});
static FBotWord W_fly(TEXT("village_fly"),[](UWorld*Wd,const TArray<FString>&A){if(auto*V=TheVillage(Wd)){V->FlyLen=A.Num()?FCString::Atof(*A[0]):25;V->FlyT=0;}});
static FBotWord W_eve(TEXT("village_dusk"),[](UWorld*Wd,const TArray<FString>&A){if(auto*V=TheVillage(Wd))V->Evening(!(A.Num()&&A[0]==TEXT("0")));}); // scene setting for the night still only
static FBotWord W_face(TEXT("village_face"),[](UWorld*Wd,const TArray<FString>&A){if(auto*V=TheVillage(Wd)){V->bFace=A.Num()>1;if(V->bFace){V->FaceAt=FVector2D(FCString::Atof(*A[0]),FCString::Atof(*A[1]));V->FaceR=A.Num()>2?FCString::Atof(*A[2]):130;}}});
static FBotWord W_folk(TEXT("village_who"),[](UWorld*Wd,const TArray<FString>&){if(auto*V=TheVillage(Wd))for(auto&F:V->Folk)UE_LOG(LogUG,Display,TEXT("bot: who %-18s state %d step %d at %.0f %.0f %.0f"),*F.Name,(int)F.S,F.Step,F.P.X,F.P.Y,F.P.Z);});
