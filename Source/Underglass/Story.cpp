#include "Story.h"
#include "Critter.h"
#include "Bot.h"
#include "UGHud.h"
#include "Living.h"
#include "Small.h"
#include "Goo.h"
#include "Wet.h"
#include "Sound_.h"
#include "Underglass.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "Pool.h"
#include "Hold.h"
#include "Engine/ExponentialHeightFog.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "EngineUtils.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/Paths.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
static AJelly* Jel(const UObject*O){return Cast<AJelly>(UGameplayStatics::GetPlayerPawn(O,0));}
static UMaterialInterface* Mt(const TCHAR*P){return LoadObject<UMaterialInterface>(nullptr,P);}
// ---- dew
ADew::ADew(){PrimaryActorTick.bCanEverTick=true;Ism=CreateDefaultSubobject<UInstancedStaticMeshComponent>("Ism");RootComponent=Ism;Ism->SetCollisionEnabled(ECollisionEnabled::NoCollision);Ism->NumCustomDataFloats=2;Ism->SetCastShadow(false);}
void ADew::BeginPlay()
{
	Super::BeginPlay();Ism->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere")));Ism->SetMaterial(0,Mt(TEXT("/Game/Jelly/M_Water.M_Water")));TArray<FTransform> T;
	for(auto&d:Drops){FHitResult H;FVector P(d.X,d.Y,d.Z);if(GetWorld()->LineTraceSingleByChannel(H,P+FVector(0,0,60),P-FVector(0,0,900),ECC_GameTraceChannel1))P=H.ImpactPoint+H.ImpactNormal*d.W*.72f;D.Add({P,FVector::ZeroVector,(float)d.W,0,FMath::FRand()*9});T.Add(FTransform(FQuat::Identity,P,FVector(d.W/50)));}
	Total=D.Num();Ism->AddInstances(T,false,true);for(int i=0;i<D.Num();i++){Ism->SetCustomDataValue(i,0,D[i].R);Ism->SetCustomDataValue(i,1,D[i].T);}Ism->MarkRenderStateDirty();
}
void ADew::Spill(const FVector&P,const FVector&V,float R,float Wait)
{
	int k=-1,Old=0;float A=-1;for(int i=0;i<D.Num();i++)if(D[i].Extra){if(D[i].S==3){k=i;break;}if(D[i].Age>A){A=D[i].Age;Old=i;}}
	const int Spilled=D.Num()-Total;if(k<0&&Spilled>=64)k=Old;
	if(k<0){k=D.Num();D.AddDefaulted();Ism->AddInstance(FTransform(FQuat::Identity,P,FVector(R/50)),true);}
	auto&d=D[k];d.P=P;d.V=V;d.R=R;d.S=1;d.T=GetWorld()->GetTimeSeconds();d.Hold=Wait;d.Extra=true;d.Age=0;Ism->SetCustomDataValue(k,0,R);Ism->SetCustomDataValue(k,1,d.T);
}
void ADew::Tick(float Dt)
{
	Super::Tick(Dt);if(!J.IsValid()){J=Jel(this);if(J.IsValid())J->OnEvent.AddLambda([this](const FJellyEvent&E){if(E.Kind==FJellyEvent::Splat&&E.Power>260)for(auto&d:D)if(d.S==0&&FVector::Dist(d.P,E.P)<E.Power*.62f){d.V=(d.P-E.P).GetSafeNormal()*E.Power*.18f+FVector(0,0,E.Power*FMath::FRandRange(.22f,.42f));d.S=1;}});return;}
	if(!bSat&&GetWorld()->GetTimeSeconds()>1){bSat=true;int Fell=0;FCollisionQueryParams Qs(SCENE_QUERY_STAT(DewSit),true,J.Get());for(auto&d:D)if(d.S==0){bool Held=false;static const FVector Ds[]={{0,0,-1},{1,0,0},{-1,0,0},{0,1,0},{0,-1,0},{0,0,1},{.7,0,-.7},{-.7,0,-.7},{0,.7,-.7},{0,-.7,-.7}};for(auto&v:Ds){FHitResult H;if(GetWorld()->LineTraceSingleByChannel(H,d.P-v*4,d.P+v*(d.R*1.5f+14),ECC_Visibility,Qs)){Held=true;break;}}if(!Held){d.S=1;d.V=FVector::ZeroVector;Fell++;}}UE_LOG(LogUG,Display,TEXT("dew: %d of %d drops had nothing under them and fell"),Fell,D.Num());}
	Dt=FMath::Min(Dt,.04f);const FVector C=J->Com();const float R=48*J->Size;Chain-=Dt;if(Chain<0)Run=0;const float t=GetWorld()->GetTimeSeconds();bool Any=false;FCollisionQueryParams Q(SCENE_QUERY_STAT(Dew),false,J.Get());
	for(int i=0;i<D.Num();i++){auto&d=D[i];if(d.S==3)continue;d.Hold-=Dt;d.Age+=Dt;const FVector to=C-d.P;const float l=to.Size();if(l>1600&&d.S==0)continue;Any=true;FVector S(1.f,1.f,.80f);FQuat Rt=FQuat::Identity;
		if(d.S<2&&d.Hold<=0&&l<R+d.R+64&&J->Essence!=EEssence::Frost)d.S=2;
		if(d.S==1){d.V.Z-=980*Dt;const FVector n=d.P+d.V*Dt;FHitResult H;if(GetWorld()->LineTraceSingleByChannel(H,d.P,n,ECC_GameTraceChannel1,Q)){d.P=H.ImpactPoint+H.ImpactNormal*d.R*.72f;if(d.V.Size()<160){d.S=0;d.V=FVector::ZeroVector;}else d.V=d.V.MirrorByVector(H.ImpactNormal)*.35f;d.T=t;}else d.P=n;S=FVector(1);}
		if(d.S==2){d.V+=to.GetSafeNormal()*Dt*5200;d.V*=FMath::Exp(-5*Dt);d.P+=d.V*Dt;const float st=FMath::Clamp(d.V.Size()/500,0.f,.9f);S=FVector(1-.35f*st,1-.35f*st,1+st);Rt=FRotationMatrix::MakeFromZ(to.GetSafeNormal()).ToQuat();
			if(l<R*.82f){d.S=3;if(!d.Extra)Taken++;Run++;Chain=1.1f;{const auto*St=AStory::Get(GetWorld());const float Top=St?St->Cap():1.75f;const float g=.0105f*FMath::Pow(d.R/12.f,1.5f)*(d.Extra||!St?1.f:1.f+.8f*St->Woken());if(J->SizeGoal<Top)J->SizeGoal=FMath::Min(Top,J->SizeGoal+g);}S=FVector(0.0001);UGSound(this,FString::Printf(TEXT("dew_%d"),FMath::Clamp(Run,1,6)),d.P,.9f);if(auto*G=AGoo::Get(GetWorld()))G->Burst(d.P,-to.GetSafeNormal(),140,3,.3f,1.2f,FVector::ZeroVector);J->Kick(to.GetSafeNormal()*16);}}
		const float w=.05f*FMath::Sin((t-d.T)*31)*FMath::Exp(-3*FMath::Max(0.f,t-d.T))+.012f*FMath::Sin(t*2.1f+i);S*=FVector(1+w,1+w,1-1.6f*w);Ism->UpdateInstanceTransform(i,FTransform(Rt,d.P,S*(d.R/50)),true,false,true);}
}
// ---- essences
AEssenceSource::AEssenceSource(){PrimaryActorTick.bCanEverTick=true;Blob=CreateDefaultSubobject<UStaticMeshComponent>("Blob");RootComponent=Blob;Blob->SetCollisionEnabled(ECollisionEnabled::NoCollision);Blob->SetMobility(EComponentMobility::Movable);Blob->SetGenerateOverlapEvents(false);Light=CreateDefaultSubobject<UPointLightComponent>("Light");Light->SetupAttachment(Blob);Light->SetCastShadows(false);Light->SetAttenuationRadius(420);}
void AEssenceSource::BeginPlay()
{
	Super::BeginPlay();Home=GetActorLocation();Blob->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere")));auto*M=UMaterialInstanceDynamic::Create(Mt(TEXT("/Game/Jelly/M_Essence.M_Essence")),this);
	const FLinearColor Sg=Kind==EEssence::Honey?FLinearColor(.006f,.030f,.16f):Kind==EEssence::Frost?FLinearColor(.050f,.012f,.006f):FLinearColor(.10f,.004f,.030f);const FLinearColor Gl=Kind==EEssence::Honey?FLinearColor(.9f,.38f,.03f):Kind==EEssence::Frost?FLinearColor(.35f,.75f,1.f):FLinearColor(.08f,1.f,.55f);
	if(M){M->SetVectorParameterValue("Absorb",Sg);M->SetVectorParameterValue("Tint",Gl);M->SetScalarParameterValue("Self",Kind==EEssence::Glow?1.4f:Kind==EEssence::Frost?.10f:.05f);}Blob->SetMaterial(0,M);Light->SetLightColor(Gl);Light->SetIntensity(Kind==EEssence::Glow?5200:700);
}
void AEssenceSource::Tick(float Dt)
{
	Super::Tick(Dt);auto*J=Jel(this);if(!J)return;const float t=GetWorld()->GetTimeSeconds();if(Away>0){Away-=Dt;Grow=0;Blob->SetVisibility(false);Light->SetVisibility(false);return;}
	Blob->SetVisibility(true);Light->SetVisibility(true);Grow=FMath::Min(1.f,Grow+Dt*.4f);const float w=.035f*FMath::Sin(t*2.3f+Home.X);Blob->SetWorldScale3D(FVector(1+w,1+w,.86f-w)*.62f*Grow);
	if(Grow>.9f&&FVector::Dist(J->Com(),Home)<48*J->Size+44){Away=9;if(Kind==EEssence::Frost)J->Kick(-J->Vel()*.88f);/* solid with a clunk, not skating off the shelf */J->Essence=Kind;J->EssenceTime=Seconds;const TCHAR*N[]={TEXT(""),TEXT("honey"),TEXT("frost"),TEXT("glow")};UGSound(this,FString::Printf(TEXT("essence_%s"),N[(int)Kind]),Home,1);if(auto*G=AGoo::Get(GetWorld()))G->Burst(Home,FVector::UpVector,420,26,.5f,3.4f,FVector::ZeroVector);
		if(auto*S=AStory::Get(GetWorld())){if(Kind==EEssence::Honey)S->Say(TEXT("HONEY"),TEXT("I'm sticky all over! Now I can walk up glass and hang off the ceiling."));if(Kind==EEssence::Frost&&!S->Done[AStory::Bell]){S->Quiet_=false;S->GoalT=9;}if(Kind==EEssence::Frost)S->Say(TEXT("FROST"),TEXT("I'm an ice cube! I'm slidey, but I can smash GLASS now. Hold R to shake it off!"));if(Kind==EEssence::Glow)S->Say(TEXT("GLOW"),TEXT("I'm a lamp! Dark corners, no problem. Sleepy mushrooms and moths LOVE it when I roll past."));}}
}
// ---- the can
ACan::ACan(){PrimaryActorTick.bCanEverTick=true;Stuff="metal";Mass=340;}
void ACan::BeginPlay(){Super::BeginPlay();const FVector Now=GetActorTransform().InverseTransformPosition(Mesh->GetCenterOfMass());Mesh->SetCenterOfMass(FVector(-139,0,560)-Now);} // full of water: the weight is in the drum, not the spout
static float GCanUp=1;static FBotRead RCan(TEXT("can_up"),[](const UWorld*){const double V=GCanUp;GCanUp=1;return V;});static TAutoConsoleVariable<float> CanSlosh(TEXT("ug.CanSlosh"),10,TEXT("how hard the water carries a tipping can"));
void ACan::Tick(float Dt)
{
	Super::Tick(Dt);const FVector U=GetActorUpVector();if(!bSpilling&&U.Z<.55f&&GetWorld()->GetTimeSeconds()>2){bSpilling=true;UGSound(this,"fountain_burst",GetActorLocation(),.9f);}
	GCanUp=FMath::Min(GCanUp,(float)U.Z);
	// knocked off balance, the water inside slops to the low side and carries it on over: one good hit is enough
	if(!bSpilling&&U.Z<.9986f&&U.Z>.5f&&GetWorld()->GetTimeSeconds()>4&&Mesh->IsSimulatingPhysics())Mesh->AddTorqueInRadians(FVector::CrossProduct(FVector::UpVector,U).GetSafeNormal()*CanSlosh.GetValueOnGameThread(),NAME_None,true);
	if(bSpilling&&Water>0){Water-=Dt;const FTransform T=GetActorTransform();FVector Mouth=T.TransformPosition(FVector(-260,0,780));if(U.Z<-.2f)Mouth=T.TransformPosition(FVector(-100,0,820));const FVector Out=(U+FVector(0,0,-.3f)).GetSafeNormal();if(auto*W=AWet::Get(GetWorld()))W->Pour(Mouth,Out*FMath::Lerp(90.f,420.f,FMath::Min(1.f,Water/9)),120,Dt);Mesh->SetMassOverrideInKg(NAME_None,FMath::Max(150.f,Mass*Water/16));
		if(Water<12.5f)if(auto*S=AStory::Get(GetWorld()))if(!S->Done[AStory::Can])S->Complete(AStory::Can,GetActorLocation());}
}
static constexpr float CanNeeds=19;   // grams that tip the can with one good launch
static const FVector Font(-6200,0,-2800);static constexpr float PoolZ=-1722;
// ---- what they left behind
struct FMem{const TCHAR*Id;FVector At;const TCHAR*B;const TCHAR*S;};
static const FMem Mem[AStory::MemoryCount]={
	{TEXT("mem_cup"),FVector(-2050,-750,60),TEXT("THE TEACUP"),TEXT("My old bedroom! It was fine until somebody tried to put tea in it.")},
	{TEXT("mem_seeds"),FVector(-2550,1130,60),TEXT("MOONFLOWER SEED"),TEXT("Wren and Nan are growing these for the flower show. Nobody tell the snail.")},
	{TEXT("mem_labels"),FVector(-2715,590,60),TEXT("OUR NAMES"),TEXT("Wren spelled us both out in plant labels! Mine's the one with two Ps, so mine's better.")},
	{TEXT("mem_lantern"),FVector(2840,-960,60),TEXT("THE LANTERN"),TEXT("Wren reads me comics by this when it gets dark. She does all the voices.")},
	{TEXT("mem_key"),FVector(6440,-1320,1140),TEXT("NAN'S KEY"),TEXT("So THAT'S where it went! Nan's been hunting for this since Monday. I'll tell her after my swim.")},
	{TEXT("mem_watch"),FVector(2200,-2700,-2740),TEXT("NAN'S WATCH"),TEXT("Wren gets home from school at four. I can't actually read a watch, so I'd better hurry!")},
	{TEXT("mem_specs"),FVector(-2200,-3300,-2740),TEXT("NAN'S GLASSES"),TEXT("She's got another pair on her head, and she's looking for those too.")},
	{TEXT("mem_boat"),FVector(-4700,-2100,-2740),TEXT("BOAT NUMBER ELEVEN"),TEXT("Wren keeps folding me boats and I keep sinking them. We're a really good team.")}};
int32 AStory::Remembered() const{int32 n=0;for(auto&m:Mem)n+=Notes.Contains(m.Id);return n;}
void AStory::Memories(float Dt)
{
	if(!Glow.Num())for(auto&m:Mem){auto*L=NewObject<UPointLightComponent>(this);L->SetupAttachment(RootComponent);L->SetCastShadows(false);L->SetLightColor(FLinearColor(1,.72f,.38f));L->SetAttenuationRadius(520);L->SetIntensity(0);L->RegisterComponent();L->SetWorldLocation(m.At+FVector(0,0,190));Glow.Add(L);}
	const float t=GetWorld()->GetTimeSeconds();const FVector C=J->Com();
	for(int i=0;i<MemoryCount;i++){const auto&m=Mem[i];const bool Had=Notes.Contains(m.Id);Glow[i]->SetIntensity(FMath::FInterpTo(Glow[i]->Intensity,Had?0.f:5200.f*(.7f+.3f*FMath::Sin(t*1.7f+i)),Dt,1.5f));
		if(!Had&&SayT<=0&&!Queue.Num()&&!Shots.Num()&&RideT<0&&Play>21&&FMath::Abs(C.Z-m.At.Z)<420&&FVector::Dist2D(C,m.At)<330+60*J->Size){Notes.Add(m.Id);Say(m.B,m.S,6.5f);UGSound(this,"bloom",m.At,.55f,.8f);if(auto*G=AGoo::Get(GetWorld()))G->Dust(m.At+FVector(0,0,60),FVector::UpVector,160,10,26);Save();}}
	// lines that wait their turn, so nothing talks over anything else
	if(SayT>0||Shots.Num())Gap=.7f;else if((Gap-=Dt)<0&&Queue.Num()){auto q=Queue[0];Queue.RemoveAt(0);Say(q.B,q.S,q.T);}
	// Pip is not introduced, Pip turns up: a hello, then the idea a while later, then the snag
	const bool Fresh=!Woken()&&!Done[Finale];
	if(Intro==0){Intro=Fresh&&Play<5?1:3;if(Intro==1)Next(TEXT("OH! HELLO!"),TEXT("I'm Pip. Ooh, look at all this stuff!"),4.5f);}
	else if(Intro==1&&Play>26&&!Done[0]&&!Done[1]&&!Done[2]&&SayT<=0&&!Queue.Num()){Intro=2;Next(TEXT("WAIT. IS THAT A FOUNTAIN?"),TEXT("Right over there! I could do the best cannonball in the WORLD off that!"),5.5f);if(!UBot::Active())Shot(FVector(-3300,-1500,-500),FVector(-6200,0,-1850),3.6f);}
	else if(Intro==2&&Play>42&&!Done[0]&&!Done[1]&&!Done[2]&&SayT<=0&&!Queue.Num()){Intro=3;Next(TEXT("AW, IT'S EMPTY"),TEXT("No water, no cannonball. Hang on, Nan's big watering can is FULL of water!"),5.5f);if(!UBot::Active())Shot(FVector(900,-700,1250),FVector(1800,550,480),3.6f);}
}
// somebody has been here
void AStory::Boat()
{
	if(bBoat)return;bBoat=true;auto*M=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Mesh/SM_PaperBoat.SM_PaperBoat"));if(!M)return;FVector P(-6200+690,RideS*330,PoolZ+45);
	auto*A=GetWorld()->SpawnActor<AStaticMeshActor>(P,FRotator(0,RideS*62,0));if(!A)return;A->SetMobility(EComponentMobility::Movable);A->GetStaticMeshComponent()->SetStaticMesh(M);A->SetActorScale3D(FVector(.36f));if(auto*Wh=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Mat/MI_salt.MI_salt")))for(int k=0;k<A->GetStaticMeshComponent()->GetNumMaterials();k++){auto*Pm=UMaterialInstanceDynamic::Create(Wh,A);Pm->SetScalarParameterValue("Dust",0);Pm->SetScalarParameterValue("Moss",0);Pm->SetScalarParameterValue("Relief",0);Pm->SetScalarParameterValue("Gain",1.7f);A->GetStaticMeshComponent()->SetMaterial(k,Pm);}   // folded this evening
	{auto*C=A->GetStaticMeshComponent();C->SetCollisionProfileName(TEXT("PhysicsActor"));C->SetSimulatePhysics(true);C->SetMassOverrideInKg(NAME_None,7);C->SetPhysicsLinearVelocity(FVector(-60,RideS*110,0));A->Tags.Add("Floats");}   // and it floats
	Shot(P+FVector(1050,RideS*980,620),P+FVector(-60,RideS*180,20),7);
}
// ---- the story
AStory*AStory::Get(const UWorld*W){for(TActorIterator<AStory>It(W);It;++It)return *It;return nullptr;}
AStory::AStory(){PrimaryActorTick.bCanEverTick=true;PrimaryActorTick.TickGroup=TG_PostPhysics;RootComponent=CreateDefaultSubobject<USceneComponent>("Root");}
void AStory::BeginPlay(){Super::BeginPlay();UGPreloadSounds();Mpc=LoadObject<UMaterialParameterCollection>(nullptr,TEXT("/Game/Mat/MPC_World.MPC_World"));for(TActorIterator<ADew>It(GetWorld());It;++It)Dew=*It;}
void AStory::Say(const FString&B,const FString&S,float T){T=FMath::Max(T,2.4f+(B.Len()+S.Len())/17.f);Big=B;Small=S;SayLen=T;SayT=T;if(!B.IsEmpty()||!S.IsEmpty())UGSound(this,"pop_up",J.IsValid()?J->Com():FVector::ZeroVector,.45f);}
void AStory::Note(FName Id,const FString&X){if(Notes.Contains(Id))return;Notes.Add(Id);NoteText=X;NoteLen=NoteT=2.6f+X.Len()/17.f;UGSound(this,"pop_up",J.IsValid()?J->Com():FVector::ZeroVector,.5f);Bubbles++;}
// Keeps the framing that was asked for if it is clear, otherwise walks round the subject (and a little higher) until the whole drift of the shot has a clean line.
void AStory::Shot(const FVector&F0,const FVector&A,float S,TFunction<void()> Then)
{
	const FVector O=F0-A;const float D=O.Size(),Yaw=O.Rotation().Yaw,El=O.Rotation().Pitch;FVector Best=F0;float Score=-1;FCollisionQueryParams Q(SCENE_QUERY_STAT(Shot),true,this);
	// leaves stop nobody walking, but one big frond in front of the lens hides the whole star of the shot
	TArray<FVector4> Leafy;for(TActorIterator<AActor>It(GetWorld());It;++It){TInlineComponentArray<UInstancedStaticMeshComponent*> Is(*It);for(auto*I:Is)if(I->GetStaticMesh()&&I->GetStaticMesh()->GetName().Contains(TEXT("Fern"))||I->GetStaticMesh()&&I->GetStaticMesh()->GetName().Contains(TEXT("Broadleaf"))){const auto B=I->GetStaticMesh()->GetBounds();for(int n=0;n<I->GetInstanceCount();n++){FTransform X;I->GetInstanceTransform(n,X,true);const FVector C=X.TransformPosition(B.Origin);const float R=B.SphereRadius*X.GetMaximumAxisScale();if(R>90&&FVector::Dist(C,A)<D+R+200)Leafy.Add(FVector4(C,R*.62f));}}}
	auto Veiled=[&](const FVector&P){float w=0;for(auto&L:Leafy){const FVector C(L);const FVector N=FMath::ClosestPointOnSegment(C,P,A+(P-A).GetSafeNormal()*FMath::Min(260.f,D*.3f));const float d=FVector::Dist(N,C)/L.W;if(d<1)w=FMath::Max(w,1-d*.5f);}return w;};
	for(int k=0;k<60&&Score<1;k++)
	{
		const int a=k%20,u=k/20;const float y=Yaw+((a+1)/2)*(a%2?18.f:-18.f),e=FMath::Clamp(El+u*14.f,-60.f,70.f);const FVector P=A+FRotator(e,y,0).Vector()*D;float Ok=1;
		const FVector Sd=FVector::CrossProduct((A-P).GetSafeNormal(),FVector::UpVector);for(int i=-1;i<=1;i++){const FVector E=P+Sd*(i*85.f)+FVector(0,0,25*(i+1));if(GetWorld()->OverlapBlockingTestByChannel(E,FQuat::Identity,ECC_Visibility,FCollisionShape::MakeSphere(70),Q)){Ok=0;break;}FHitResult H;const float Skip=FMath::Min(750.f,D*.45f);if(GetWorld()->SweepSingleByChannel(H,E,A+(E-A).GetSafeNormal()*Skip,FQuat::Identity,ECC_Visibility,FCollisionShape::MakeSphere(45),Q))Ok=FMath::Min(Ok,H.Time*.9f);}
		if(Ok>0)Ok-=.55f*Veiled(P);
		if(Ok>Score){Score=Ok;Best=P;}
	}
	UE_LOG(LogUG,Display,TEXT("shot at %s: clear %.2f, moved %.0f"),*A.ToCompactString(),Score,FVector::Dist(Best,F0));Shots.Add({Best,A,S,0,Then});
}
bool AStory::Cinema(FMinimalViewInfo&Out,float Dt)
{
	if(RideT>=0&&J.IsValid())
	{	// three shots: beside the fountain, up with Pip over the roof and the garden, and back at the fountain for the landing
		const FVector C=J->Com(),Fo(-6200,RideS*560,-1500);const float in=FMath::SmoothStep(0.f,.9f,RideT);FVector E,L;float Fv=56;
		if(RideT<4.1f){E=FVector(-3350,RideS*-350,-880);L=FMath::Lerp(Fo,C,.6f);}
		else if(RideT<13.35f){const float a=FMath::SmoothStep(6.6f,8.4f,RideT);E=C+FMath::Lerp(FVector(330,RideS*430,-540),FVector(1180,-520,330),a);L=C+FMath::Lerp(FVector(0,0,60),FVector(-300,330,-40),a);Fv=FMath::Lerp(78.f,64.f,a);}
		else{const float a=FMath::SmoothStep(16.6f,20.f,RideT);E=FMath::Lerp(FVector(-3350,RideS*-250,-1050),FVector(-4750,RideS*760,-1370),a);L=RideT<15.75f?FMath::Lerp(Fo,C,FMath::Clamp(1-(float)(C.Z+1500)/9000,.25f,1.f)*.8f):FMath::Lerp(Fo,C+FVector(0,0,20),a);Fv=FMath::Lerp(60.f,46.f,a);if(RideT>15.75f){const float k=FMath::Exp(-(RideT-15.75f)*3)*26;E+=FVector(0,FMath::Sin(RideT*61)*k,FMath::Sin(RideT*47)*k);}}
		const FQuat Q=(L-E).ToOrientationQuat();Out.Location=FMath::Lerp(Out.Location,E,in);Out.Rotation=FQuat::Slerp(Out.Rotation.Quaternion(),Q,in).Rotator();Out.FOV=FMath::Lerp(Out.FOV,Fv,in);Out.PostProcessSettings.DepthOfFieldFocalDistance=FVector::Dist(Out.Location,C);Out.PostProcessSettings.DepthOfFieldFstop=FMath::Lerp(Out.PostProcessSettings.DepthOfFieldFstop,RideT>6.6f&&RideT<13.35f?16.f:5.6f,in);Bars=in;Mix=0;return true;
	}
	if(SlowT>0){SlowT-=FApp::GetDeltaTime();/* the smash in slow motion, by the wall clock */const float k=SlowT<=0?1.f:SlowT>.45f?.24f:FMath::Lerp(1.f,.24f,SlowT/.45f);UGameplayStatics::SetGlobalTimeDilation(this,k);}
	const bool On=Shots.Num()>0;Mix=FMath::FInterpConstantTo(Mix,On?1.f:0.f,Dt,.9f);Bars=Mix;if(J.IsValid())J->bInputLocked=On;if(On){auto&s=Shots[0];if(s.T==0){CP=s.From;CA=s.At;}s.T+=Dt;const float e=s.T/s.Len;const FVector Side=FVector::CrossProduct((s.At-s.From).GetSafeNormal(),FVector::UpVector);CP=s.From+Side*(e-.5f)*170+FVector(0,0,50*e);CA=s.At;if(s.T>=s.Len){auto Th=s.Then;Shots.RemoveAt(0);if(Th)Th();}}
	if(Mix<=0)return false;const float m=FMath::SmoothStep(0.f,1.f,Mix);const FQuat Q=(CA-CP).ToOrientationQuat();Out.Location=FMath::Lerp(Out.Location,CP,m);Out.Rotation=FQuat::Slerp(Out.Rotation.Quaternion(),Q,m).Rotator();Out.FOV=FMath::Lerp(Out.FOV,46.f,m);Out.PostProcessSettings.DepthOfFieldFocalDistance=FMath::Lerp(Out.PostProcessSettings.DepthOfFieldFocalDistance,(float)FVector::Dist(CP,CA),m);Out.PostProcessSettings.DepthOfFieldFstop=FMath::Lerp(Out.PostProcessSettings.DepthOfFieldFstop,FMath::Clamp((float)FVector::Dist(CP,CA)/480.f,2.2f,8.f),m);return true;
}
void AStory::Complete(int32 I,const FVector&At)
{
	if(Done[I])return;Done[I]=true;int n=Done[0]+Done[1]+Done[2];if(I<3)LifeGoal=n/3.f;
	if(I==Can){Say(TEXT("TIMBERRR!"),TEXT("That was SO much louder than I thought it'd be. Oh wow, look at that leaf go!"),6);UGSound(this,"valve_open",At,1);
		Shot(FVector(900,-900,620),At,3.4f);Shot(FVector(2500,-1300,520),FVector(3700,-200,-100),4.6f);for(TActorIterator<ALeaf>It(GetWorld());It;++It)if(It->Grown<.01f)It->GrowTo=1;if(auto*W=AWet::Get(GetWorld()))W->Pour(FVector(200,300,500),FVector(0,0,-10),40,10);Next(TEXT("I'VE GOT A BRIDGE!"),TEXT("It goes all the way over to the plant shelves. Best leaf I've ever met."),6.5f);}
	if(I==Bell){Say(TEXT("SMASHED IT!"),TEXT("Sorry about the glass, Nan! But look at the SIZE of that flower!"),6);UGSound(this,"bloom",At,1);for(TActorIterator<AFlower>It(GetWorld());It;++It)if(It->OpenTo<.5f)It->OpenTo=1;Shot(At+FVector(-1380,-1620,640),At+FVector(0,0,440),2.6f);Mix=1;SlowT=1.5f;if(J.IsValid()&&J->Essence==EEssence::Frost)J->EssenceTime=FMath::Min(J->EssenceTime,3.f);Shot(At+FVector(-1000,900,700),At+FVector(0,0,350),5.5f);Next(TEXT("NICE STRETCH!"),TEXT("I'd be stiff too if I'd been stuck in a jar. Right, who's good at fixing pipes?"),6.5f);}
	if(I==Pipe){Say(TEXT("WATER! WE HAVE WATER!"),TEXT("Thanks, beetle! You're very scary and you've been a huge help."),6);UGSound(this,"valve_open",At,1);Shot(At+FVector(900,-900,500),At,4);}
	// each waking is a growth you can feel: the body takes in the new water all at once
	if(J.IsValid()&&I<3){static const float Up[]={1.3f,1.3f,1.75f,2.6f};J->SizeGoal=FMath::Max(J->SizeGoal,Up[n]);}
	Quiet_=false;GoalT=n==3?18:11;if(n==3&&FillT<0){FillT=0;Shot(FVector(-3900,-1500,-900),FVector(-6200,0,-1700),6,[this]{Say(TEXT("IT'S FILLING UP!"),TEXT("This is it! Everybody out of the splash zone, I'm coming in!"),6);});}
	Save();
}
TArray<AStory::FGoal> AStory::Goals()
{
	const float Grams=J.IsValid()?14*FMath::Pow(J->Size,3.f):14;const bool Frozen=J.IsValid()&&J->Essence==EEssence::Frost;
	TArray<FGoal> G;for(TActorIterator<ACan>It(GetWorld());It;++It)G.Add({TEXT("Nan's watering can is full to the top. I'm going to knock it over!"),It->GetActorLocation()+FVector(0,0,500),Done[Can],
		Grams<CanNeeds?FString::Printf(TEXT("I'm too light, though. Drinking dewdrops makes me bigger!   (%.0f of %.0f grams)"),FMath::Min(Grams,CanNeeds-1),CanNeeds):FString(TEXT("I'm heavy enough now! Up on the crate, then I'll fling myself right at it."))});
	FVector B(6250,0,0),Mint(0);float Bd=1e9f;for(TActorIterator<AUGProp>It(GetWorld());It;++It)if(It->Pieces=="Cloche")B=It->GetActorLocation()+FVector(0,0,700);
	for(TActorIterator<AEssenceSource>It(GetWorld());It;++It)if(It->Kind==EEssence::Frost&&FVector::Dist(It->GetActorLocation(),B)<Bd){Bd=FVector::Dist(It->GetActorLocation(),B);Mint=It->GetActorLocation()+FVector(0,0,120);}
	G.Add({TEXT("There's a giant flower stuck under that glass bell. Let's smash it open!"),Frozen||Bd>1e8f||Done[Bell]||!Done[Can]?B:Mint,Done[Bell],
		!Done[Can]?FString(TEXT("It's too far to jump. That droopy leaf would reach, if somebody watered it.")):Frozen?FString::Printf(TEXT("I'm solid as a rock! Quick, fling me at the glass before I thaw!   (%.0f seconds)"),J->EssenceTime):FString(TEXT("I'm too squishy to break it. There's frosty mint at the top of those books, though!"))});
	for(TActorIterator<AStandpipe>It(GetWorld());It;++It)G.Add({TEXT("This pipe's rusted shut, and I'm much too squishy to budge it."),It->GetActorLocation()+FVector(0,0,500),Done[Pipe],
		FString::Printf(TEXT("That grumpy beetle could, though! I'll stand by the pipe and dodge.   (%d of 3 bonks)"),It->Hits)});
	for(int i=0;i<G.Num();i++)G[i].Id=i;
	// one thing at a time: the next idea turns up when the last one is done, or when Pip has already found it
	const FVector C=J.IsValid()?J->Com():FVector::ZeroVector;if(G.Num()==3){const bool Floor=C.Z<-1500&&FVector::Dist2D(C,G[2].At)<3000;
		if(!Done[Pipe]&&!(Done[Can]&&Done[Bell])&&!Floor)G.RemoveAt(2);if(!Done[Bell]&&!Done[Can]&&FVector::Dist2D(C,B)>2200)G.RemoveAt(1);}
	if(Done[0]&&Done[1]&&Done[2])G={{TEXT("The fountain's full! Time for the biggest cannonball in history."),FVector(-6200,0,-900),Done[Finale],TEXT("Right down the far end, up the side, and SPLASH!"),3}};if(Done[Finale])G={{BestDive>0?FString::Printf(TEXT("Cannonball contest! My best is %.1f out of 10. Can I go higher?"),BestDive):FString(TEXT("Cannonball contest! Every dive gets marks out of 10 now.")),FVector(-6200,0,-900),false,TEXT("Jump off something tall over the fountain. Bigger Pip, bigger splash!"),3}};return G;
}
void AStory::Bind()
{
	bBound=true;for(TActorIterator<AUGProp>It(GetWorld());It;++It)It->OnBroke.AddLambda([this](AUGProp*P){if(P->Pieces=="Cloche")Complete(Bell,P->GetActorLocation());else if(P->Pieces=="Teacup")Note("cup",TEXT("Whoops! That was the good china."));else if(P->Pieces=="Jar")Note("jar",TEXT("It was like that when I got here."));else Note("pot",TEXT("Nan's got loads of pots. She won't miss one. Or two."));});
	J->OnEvent.AddLambda([this](const FJellyEvent&E){if(E.Kind==FJellyEvent::Puddle)Note("flat",TEXT("I'm a puddle! I could slide under a door like this."));if(E.Kind==FJellyEvent::Splat&&E.Power>1500)Note("fall",TEXT("Did you SEE how far I fell? I didn't even spill!"));});Load();
}
void AStory::Hints(float Dt)
{
	if(SayT<=0)HintT-=Dt;HintClock+=Dt;
	// a player who has gone a while without getting anywhere is shown the plan again
	// nobody is told the same thing twice: a marker comes up quietly, and once in a long while Pip has a fresh idea about it, plainer each time
	{	const int Now=!Done[Can]?0:!Done[Bell]?1:!Done[Pipe]?2:3;if(Now!=IdeaOf){IdeaOf=Now;Idea=0;StuckT=0;}
		if(GoalT>0||RideT>=0||Done[Finale]||SayT>0||Shots.Num()){}else if(HintStep>7&&(StuckT+=Dt)>(Idea<1?75:120)&&NoteT<=0)
		{
			StuckT=0;Quiet_=true;GoalT=6;Bubbles++;const float Gm=14*FMath::Pow(J->Size,3.f);
			static const TCHAR*const I0[]={TEXT("If I got up on that wooden crate, I could give the watering can a proper shove."),TEXT("Hold RIGHT MOUSE, point me at the can, then SPACE. Wheeee, CLONK!"),TEXT("A big run-up from the far side of the crate, straight at the can. That's the plan.")};
			static const TCHAR*const I1[]={TEXT("Those green books look like stairs. I bet there's something up top."),TEXT("That frosty mint makes me go solid. Solid me versus glass bell? I like my chances!"),TEXT("Mint first, then hold RIGHT MOUSE, aim at the glass, SPACE. Quick, before I thaw!")};
			static const TCHAR*const I2[]={TEXT("That beetle's down on the floor somewhere. I should go and be really annoying."),TEXT("If I stand right by the rusty pipe and hop out of the way, he'll hit it instead of me!"),TEXT("Beetle on one side, pipe in the middle, me on the other. Three good bonks should do it.")};
			if(Now<3&&Idea<3){const bool Light=Now==0&&Gm<CanNeeds;NoteText=Light?FString(TEXT("I'm still a bit small to shove a can. Those shiny dewdrops would sort that out.")):FString((Now==0?I0:Now==1?I1:I2)[Idea]);NoteLen=NoteT=2.6f+NoteText.Len()/17.f;if(!Light)Idea++;UGSound(this,"pop_up",J->Com(),.4f);}
		}
	}
	if(!bHeavy&&J->SizeGoal>1.11f){bHeavy=true;if(!Done[Can]){Quiet_=false;GoalT=8;}}
static const TCHAR*H[]={TEXT("Move with W A S D. Look around with the mouse."),TEXT("Press SPACE to jump. To climb a wall, push into it and keep holding W."),TEXT("Roll into dew drops to drink them. You get bigger, heavier and stronger."),TEXT("To launch yourself: hold RIGHT MOUSE, scroll for more power, then press SPACE."),TEXT("Hold E and roll into a marble to swallow it. Click LEFT MOUSE to fire it out."),TEXT("Press Q to go flat and slide under things. Hold R to shake things off you."),TEXT("Hold TAB if you want to know what Pip's thinking.")};
	// fallen off the bench before the first goal: say how to get back, now and then
	if((!Done[Can]||!Done[Bell])&&J->Com().Z<-900){FellT+=Dt;if(FellT>12&&HintT<-1&&FellN<2){FellN++;FellT=-150;Hint=TEXT("Fell off? Press BACKSPACE and you'll go straight back up to where you were.");HintT=7;return;}}else FellT=FMath::Max(FellT,0.f);
	if(HintStep==7&&HintT<-1.5f){HintStep=8;Quiet_=false;GoalT=10;}
	// swallowed something a while ago and still lugging it about? say how it comes out
	if(auto*Hd=AHold::Get(GetWorld())){HeldT=Hd->Items.Num()?HeldT+Dt:0;if(HeldT>22&&!bSpat&&HintT<-1.5f){bSpat=true;Hint=TEXT("LEFT CLICK spits out whatever you've swallowed. PTOO!");HintT=6;return;}if(Hd->Fired>0)bSpat=true;}
	if(HintStep<7&&HintT<-1.5f&&Shots.Num()==0){Hint=H[HintStep++];HintT=5.5f;}
}
// the way out: the water carries the jelly clear of the upper bowl, up the hall, through the missing pane and over the roof
FVector AStory::RidePath(float t) const
{
	// round the outside and over the rim, never through the stone: a hop into the bowl, up and out, then the cannonball back down the same hole
	FVector d(RideP.X-Font.X,RideP.Y,0);d=d.GetSafeNormal();if(d.IsNearlyZero())d=FVector(0,RideS,0);const FVector s=FVector(.25f,RideS,0).GetSafeNormal(),m=(d+s).GetSafeNormal();const bool In=RideP.Z>-1760&&FVector::Dist2D(RideP,Font)<1300;auto Q=[&](const FVector&u,float r,float z){return FVector(Font.X+u.X*r,u.Y*r,z);};
	const FVector Dip=Q(s,930,-1690),Up1(-6480,RideS*1120,900),Pane(-6600,RideS*1330,6950),Over(-6600,RideS*900,8500),Top(-6350,RideS*420,8900);
	const FVector K[]={RideP,In?Q(d,980,-1450):Q(d,1660,FMath::Max(-2350.,RideP.Z)),In?Q(m,1000,-1320):Q(m,1700,-1650),Q(s,1430,-1080),Dip,Dip-FVector(0,0,35),Up1,FVector(-6600,RideS*1290,4300),Pane,Over,Top,Top+FVector(60,-60,30),Over,Pane,Up1,Dip};
	static const float Tm[]={0,.8f,1.6f,2.3f,2.95f,3.6f,4.9f,6.1f,7.0f,8.5f,10.2f,12.6f,13.6f,14.3f,15.2f,15.75f};const int n=16;
	t=FMath::Clamp(t,0.f,Tm[n-1]);int i=0;while(i<n-2&&t>Tm[i+1])i++;const float h=Tm[i+1]-Tm[i],u=(t-Tm[i])/h;auto M=[&](int k){return k==0||k==4||k==5||k==n-1?FVector::ZeroVector:(K[k+1]-K[k-1])/(Tm[k+1]-Tm[k-1]);};return FMath::CubicInterp(K[i],M(i)*h,K[i+1],M(i+1)*h,u);
}
// how wide the water can be at this height: out to the nearest bit of wall and a hair into it, never through it
static float Bowl(UPrimitiveComponent*C,const FVector&P,float Else){float m=1e9f;FCollisionQueryParams Q(SCENE_QUERY_STAT(Bowl),true);for(int i=0;i<24;i++){FHitResult H;if(C->LineTraceComponent(H,P,P+FRotator(0,i*15.f,0).Vector()*Else*2,Q))m=FMath::Min(m,(float)H.Distance);}UE_LOG(LogUG,Display,TEXT("bowl %.0f (guess %.0f)"),m>1e8f?-1:m,Else);return m>1e8f||m<Else*.3f?Else*.86f:m+7;}
// the bowl: simulated water (Pool.cpp) that rises as the pipe feeds it
void AStory::Water(float Dt)
{
	if(!bDish){bDish=true;for(TActorIterator<AStaticMeshActor> It(GetWorld());It;++It)if(auto*M=It->GetStaticMeshComponent())if(M->ComponentHasTag("PoolDish")){const FBoxSphereBounds B=M->Bounds;const float H=B.BoxExtent.Z*2,Z0=B.Origin.Z-B.BoxExtent.Z;Dish=GetWorld()->SpawnActor<APool>(B.Origin,FRotator::ZeroRotator);Dish->Set(FVector(B.Origin.X,B.Origin.Y,Z0+H*.40f),0,Bowl(M,FVector(B.Origin.X,B.Origin.Y,Z0+H*.70f),B.BoxExtent.X*.85f),H*.30f,Bowl(M,FVector(B.Origin.X,B.Origin.Y,Z0+H*.44f),B.BoxExtent.X*.5f));Dish->Fill=1;break;}}
	// the can really is full of water until it goes over
	if(!Done[Can]&&!CanPool)for(TActorIterator<ACan>It(GetWorld());It;++It){if(GetWorld()->GetTimeSeconds()<1.5f)break;const FVector P=It->GetActorTransform().TransformPosition(FVector(-155,0,395));CanPool=GetWorld()->SpawnActor<APool>(P,FRotator::ZeroRotator);if(CanPool){{const float w=Bowl(It->Mesh,P+FVector(0,0,70),232);CanPool->Set(P,0,w,70,w);}CanPool->Fill=1;}break;}
	if(CanPool){bool Up=!Done[Can];for(TActorIterator<ACan>It(GetWorld());It;++It)Up&=It->GetActorUpVector().Z>.985f&&!It->bSpilling;CanPool->Fill=FMath::FInterpConstantTo(CanPool->Fill,Up?1.f:0.f,Dt,Up?1.f:2.5f);}
	if(Dish&&Dish->Wading>.7f&&!Notes.Contains("dish")&&SayT<=0&&!Queue.Num()){Notes.Add("dish");Say(TEXT("SPLASH!"),TEXT("Nan puts this out for the robins. She says it isn't a swimming pool. It is SO a swimming pool."),6);}
	const float Full=Done[Finale]&&FillT<0?1.f:FMath::Clamp(FillT/13.f,0.f,1.f);if(Full<=0)return;if(!Basin){Basin=GetWorld()->SpawnActor<APool>(FVector(Font.X,0,-1905),FRotator::ZeroRotator);if(!Basin)return;Basin->Set(FVector(Font.X,0,-1905),230,1150,-(-1905-PoolZ),620);
		// the top bowl holds water too, right up to where it spills
		for(TActorIterator<AStaticMeshActor> It(GetWorld());It;++It)if(auto*Fm=It->GetStaticMeshComponent())if(Fm->GetStaticMesh()&&Fm->GetStaticMesh()->GetName()=="SM_Fountain")
		{
			FCollisionQueryParams Q(SCENE_QUERY_STAT(TopBowl),true);const float L=-1212;float In=0,Out=1e9f,Bot=-1e9f;for(int i=0;i<24;i++){const FVector d=FRotator(0,i*15.f,0).Vector(),O(Font.X,0,L);FHitResult H;if(Fm->LineTraceComponent(H,O+d*430,O+d*1200,Q))Out=FMath::Min(Out,430+(float)H.Distance);if(Fm->LineTraceComponent(H,O+d*430,O+d*20,Q))In=FMath::Max(In,430-(float)H.Distance);if(Fm->LineTraceComponent(H,O+d*430,O+d*430-FVector(0,0,500),Q))Bot=FMath::Max(Bot,(float)H.ImpactPoint.Z);}
			UE_LOG(LogUG,Display,TEXT("top bowl: in %.0f out %.0f bottom %.0f"),In,Out,Bot);if(Out<1e8f&&Bot>-2000&&Bot<L-20){TopBowl=GetWorld()->SpawnActor<APool>(FVector(Font.X,0,Bot),FRotator::ZeroRotator);if(TopBowl)TopBowl->Set(FVector(Font.X,0,Bot),FMath::Max(0.f,In-6),Out+7,L-Bot,FMath::Max(In+60,Out*.6f));}break;
		}}Basin->Fill=Full;if(TopBowl)TopBowl->Fill=FMath::Clamp(Full*2,0.f,1.f);
	const float Dst=FVector::Dist(J->Com(),Font),t=GetWorld()->GetTimeSeconds();if(Full<.3f||Dst>7000)return;UGVoiceLoop(this,"fountain_loop",GetUniqueID(),FVector(Font.X,0,-1500),Full,1);
	if(FMath::Fmod(t,.25f)<Dt){if(auto*W=AWet::Get(GetWorld())){W->Pour(FVector(Font.X,0,-790),FVector(FMath::Sin(t*3)*60,FMath::Cos(t*3)*60,330),30,.26f);for(int k=0;k<4;k++){const float q=k*UE_HALF_PI+.4f;W->Pour(FVector(Font.X+660*FMath::Cos(q),660*FMath::Sin(q),-1185),FVector(FMath::Cos(q)*70,FMath::Sin(q)*70,-20),16,.26f);Basin->Stir(FVector(Font.X+720*FMath::Cos(q),720*FMath::Sin(q),0),52,FMath::FRandRange(30.f,75.f));}}}
}
void AStory::Ride(float Dt)
{
	RideT+=Dt;auto*W=AWet::Get(GetWorld());auto*Gu=AGoo::Get(GetWorld());auto At=[&](float a){return RideT>=a&&RideT-Dt<a;};J->bInputLocked=true;
	const FVector C=J->Com();
	for(TActorIterator<AExponentialHeightFog> It(GetWorld());It;++It)if(auto*Fc=It->GetComponent()){if(FogWas<0)FogWas=Fc->FogDensity;const float Out=FMath::SmoothStep(6.4f,7.8f,RideT)*(1-FMath::SmoothStep(13.6f,14.6f,RideT));Fc->SetFogDensity(FogWas*FMath::Lerp(1.f,.07f,Out));break;} // the haze belongs to the glasshouse; outside it is a clear afternoon
	if(RideT<15.75f)
	{
		const FVector P=RidePath(RideT),V=(RidePath(RideT+.02f)-P)/.02f;J->Kick(V+(P-C)*6-J->Vel());
		if(RideT<2.3f&&W)W->Pour(C-FVector(0,0,170),FVector(0,0,FMath::Max(120.f,(float)V.Z*.5f)),70,Dt); // the overflow lifts Pip
		if(At(.05f))UGSound(this,"water_rush",C,.7f);if(At(2.95f)){UGSound(this,"splat_soft",C,1);if(Gu)Gu->Burst(C,FVector::UpVector,420,22,.6f,2.2f,FVector::ZeroVector);}
		if(At(3.5f)){UGSound(this,"water_rush",C,1.4f);UGSound(this,"fountain_burst",C,1.2f);}
		if(RideT>3.6f&&RideT<8&&W){W->Pour(C-FVector(0,0,160),FVector(0,0,FMath::Max(200.f,(float)V.Z*.55f)),110,Dt);W->Pour(FVector(Font.X,0,-820),FVector(FMath::Sin(RideT*9)*260,FMath::Cos(RideT*9)*260,900),70,Dt);}
		if(RideT>7&&RideT<14.4f)UGVoiceLoop(this,"wind_high",GetUniqueID(),C,FMath::Min(1.f,(RideT-7)*.8f),RideT>12.6f?1.35f:1.f);
		if(At(8.f))Say(TEXT("WOOOOOHOOOOOO!"),TEXT("I'm ON THE ROOF! I can see Nan's house! I can see EVERYTHING!"),4.3f);
		if(At(10.6f))UGSound(this,"bike_bell",C+FVector(-900,500,-200),1);
		if(At(12.9f))Say(TEXT("CANNONBAAAAALL!"),TEXT(""),2.6f);
		return;
	}
	if(At(15.75f)||(RideT-Dt<15.75f))
	{
		J->Place(FVector(Font.X+225,RideS*905,-1600));J->Kick(FVector(0,0,-300));if(Basin)Basin->Stir(FVector(Font.X+225,RideS*905,0),230,1500);UGSound(this,"cannonball",C,1.5f);UGSound(this,"fountain_burst",C,1);
		if(Gu){Gu->Burst(FVector(Font.X+225,RideS*905,PoolZ),FVector::UpVector,900,46,.8f,3.2f,FVector::ZeroVector);}
		if(W)for(int k=0;k<12;k++){const float q=k*UE_TWO_PI/12;W->Pour(FVector(Font.X+225+110*FMath::Cos(q),RideS*905+110*FMath::Sin(q),PoolZ+20),FVector(FMath::Cos(q)*330,FMath::Sin(q)*330,820+130*(k%3)),60,.55f);}
	}
	J->LookAt=FVector(8600,0,-1500);J->LookAtWeight=RideT>18?1.f:0.f;
	if(At(17.6f))UGSound(this,"bag_drop",FVector(-3600,RideS*1500,-2700),1);
	if(At(18.2f))Say(TEXT("UH OH"),TEXT("That was a school bag hitting the floor. That's Wren! She's coming this way!"),4.2f);
	if(At(19.4f))UGSound(this,"run_steps",FVector(-4300,RideS*1200,-2700),1);
	if(At(22.6f))Say(TEXT("\u201cPIP! DID YOU DO ALL THIS?\u201d"),TEXT("The flood, the flower, the broken glass... yes. That was all me."),4.4f);
	if(At(27.2f))Say(TEXT("\u201cTHAT WAS AMAZING!\u201d"),TEXT("She's laughing so much she's got hiccups. She wants to see me do it again!"),4.6f);
	if(RideT<RideEnd)return;J->LookAtWeight=0;
	J->bInputLocked=false;RideT=-1;Boat();Next(TEXT("BOAT NUMBER TWELVE"),Remembered()==MemoryCount?TEXT("Wren says I've earned it for finding everything. She also says it's unsinkable. We'll see!"):TEXT("Wren says this one's unsinkable. I give it ten minutes."),6.5f);Next(TEXT("UNDERGLASS"),FString::Printf(TEXT("%d of %d keepsakes   \u00b7   %d of %d dew   \u00b7   %d:%02d"),Remembered(),(int)MemoryCount,Dew?Dew->Taken:0,Dew?Dew->Total:0,(int)Play/60,(int)Play%60),8);Next(TEXT("AGAIN! AGAIN!"),TEXT("New rule: every cannonball gets marks out of 10. Higher is better. Bigger is better!"),6);Save();
}
void AStory::Tick(float Dt)
{
	Super::Tick(Dt);if(!J.IsValid()){J=Jel(this);if(!J.IsValid())return;}if(!bBound)Bind();
	if(auto*PC=GetWorld()->GetFirstPlayerController())if(auto*Hd=Cast<AUGHud>(PC->GetHUD()))if(Hd->Page==AUGHud::Title)return;   // nothing begins until the player does
	Play+=Dt;
	{	// the last high ground: a fall on the climb costs a key press, not the climb
		const FVector C=J->Com();if(RideT<0&&C.Z>-650&&J->Vel().Size()<420&&FMath::Abs(C.Y)<2100&&((FMath::Abs(C.X)<3250&&FMath::Abs(C.Y)<1450)||(C.X>4550&&C.X<7950))){if((HighT+=Dt)>.6f){HighP=C;HighT=0;}}else HighT=0;
		auto*PC=GetWorld()->GetFirstPlayerController();if(PC&&!J->bInputLocked&&!Shots.Num()&&C.Z<-900&&!HighP.IsZero()&&(!Done[Can]||!Done[Bell])&&(PC->WasInputKeyJustPressed(EKeys::BackSpace)))J->Place(HighP+FVector(0,0,60));
	}
	// small lives far from the lens think less often
	if((FarT-=Dt)<0){FarT=.4f;if(!bFar){bFar=true;for(TActorIterator<AActor>It(GetWorld());It;++It)if((It->IsA<ACritter>()&&!It->IsA<ABeetle>())||It->IsA<AFlower>()||It->IsA<ASpider>())Far.Add(*It);}
		FVector Eye=J->Com();if(auto*PC=GetWorld()->GetFirstPlayerController()){FRotator r;PC->GetPlayerViewPoint(Eye,r);}for(auto&w:Far)if(auto*A=w.Get()){const float d=FMath::Min(FVector::Dist(A->GetActorLocation(),Eye),FVector::Dist(A->GetActorLocation(),J->Com()));A->SetActorTickInterval(d>7000?.20f:d>3800?.066f:0);}}SayT-=Dt;if(Bars<.01f&&SayT<=0)NoteT-=Dt;if(!Shots.Num()&&SayT<=0&&Bars<.01f)GoalT-=Dt;if(!Shots.Num())Hints(Dt);
	Life=FMath::FInterpConstantTo(Life,LifeGoal,Dt,.07f);if(Mpc)if(auto*I=GetWorld()->GetParameterCollectionInstance(Mpc))I->SetVectorParameterValue("Life",FLinearColor(Life,Play,0,0));
	if(J->Essence!=EEssence::None){J->EssenceTime-=Dt*(J->Essence==EEssence::Frost&&J->In.Clench?22.f:1.f);if(J->EssenceTime<=0){J->Essence=EEssence::None;UGSound(this,"reform",J->Com(),.6f);if(auto*G=AGoo::Get(GetWorld()))G->Burst(J->Com(),FVector::UpVector,260,14,.4f,2.4f,FVector::ZeroVector);}}
	if(FillT>=0){FillT+=Dt;if(auto*W=AWet::Get(GetWorld()))if(FMath::Fmod(FillT,.5f)<Dt)W->Pour(FVector(-6200,0,-820),FVector(FMath::Sin(FillT*7)*120,FMath::Cos(FillT*7)*120,260),46,.5f);
		const FVector F(-6200,0,-1700);if(!Done[Finale]&&FillT>14&&FVector::Dist2D(J->Com(),F)<1330+45*J->Size){Done[Finale]=true;LifeGoal=1;UGSound(this,"fountain_burst",F,1);Queue.Empty();SayT=NoteT=GoalT=HintT=0;Shots.Empty();RideT=0;RideS=J->Com().Y<0?-1.f:1.f;RideP=J->Com();Save();}}
	{	// the body measured against the world
		static const float K[]={.82f,1.45f,2.05f,2.85f,99};static const TCHAR*B[]={TEXT("SMALL AS A HAZELNUT"),TEXT("BIG AS A GRAPE"),TEXT("BIG AS A WALNUT"),TEXT("BIG AS A PLUM"),TEXT("BIG AS AN ORANGE")};static const TCHAR*M[]={TEXT("I'm tiny! I can fit absolutely anywhere."),TEXT("All that dew is going straight to my middle."),TEXT("I reckon I could knock over a jar now."),TEXT("Remember all that stuff I had to climb? I can just shove it now!"),TEXT("I'm ENORMOUS! Nothing in here can stop me!")};
		int k=0;while(J->Size>K[k])k++;if(k>Stage&&J->Size>K[k-1]*1.03f&&Shots.Num()==0){Stage=k;if(SayT<0){Say(B[k],M[k],4.5f);UGSound(this,"bloom",J->Com(),.5f,1.25f-.12f*k);}}else if(k==0&&Stage>0&&SayT<0&&!Notes.Contains("nut")){Notes.Add("nut");Say(B[0],M[0],4.5f);}else if(k<Stage)Stage=k==0?0:Stage;
	}
	DiveCool-=Dt;if(J->bGrounded)DiveTop=J->Com().Z;else DiveTop=FMath::Max(DiveTop,(float)J->Com().Z);
	if(GoalT>0&&WasGoal<=0)UGSound(this,"page",J->Com(),1);WasGoal=GoalT;Memories(Dt);Water(Dt);if(RideT>=0)Ride(Dt);
}
// marks for a dive: how far he fell, how big he was
void AStory::Dive(const FVector&P)
{
	if(!Done[Finale]||RideT>=0||Shots.Num()||DiveCool>0||!J.IsValid())return;const float H=DiveTop-P.Z;if(H<170)return;DiveCool=1.5f;DiveTop=P.Z;Dives++;
	const float M=FMath::Clamp(FMath::RoundToFloat((1.f+6.2f*FMath::Sqrt(FMath::Min(H,2600.f)/2600.f)+FMath::Clamp((J->Size-.8f)*1.1f,0.f,2.8f))*2)/2,1.f,10.f);LastDive=M;const bool Top=M>BestDive+.01f;
	const TCHAR*Q=M>=10?TEXT("A PERFECT TEN! I'm retiring. No I'm not, AGAIN!"):M>=8?TEXT("Did you SEE that? I think I got the ceiling wet."):M>=6?TEXT("Proper splash! From higher up it'd be a monster."):M>=4?TEXT("Not bad! I bet a bigger run-up would help."):TEXT("That was more of a plop. I need to jump off something TALL.");
	Say(FString::Printf(TEXT("%.1f OUT OF 10!"),M),Top&&BestDive>0?FString::Printf(TEXT("New best! It was %.1f before. %s"),BestDive,Q):FString(Q),4.2f);
	if(Top){BestDive=M;UGSound(this,"bloom",P,1,1.f+.03f*M);if(Dew)for(int i=0;i<(int)M;i++)Dew->Spill(P+FVector(0,0,140),FVector(FMath::FRandRange(-420.f,420.f),FMath::FRandRange(-420.f,420.f),FMath::FRandRange(420.f,760.f)),14,.8f);if(auto*G=AGoo::Get(GetWorld()))G->Dust(P+FVector(0,0,120),FVector::UpVector,520,40,26,FLinearColor(1,.85f,.55f));Save();}
}
void AStory::Save(){if(bNoSave)return;if(FParse::Param(FCommandLine::Get(),TEXT("UGNoSave"))||(UBot::Active()&&!UBot::Saves))return;const TCHAR*S=TEXT("Save");const FString F=FPaths::ProjectSavedDir()/(UBot::Active()?TEXT("underglass_bot.ini"):TEXT("underglass.ini"));FConfigFile C;for(int i=0;i<4;i++)C.SetString(S,*FString::Printf(TEXT("Done%d"),i),Done[i]?TEXT("1"):TEXT("0"));if(J.IsValid()){const FVector P=J->Com();C.SetString(S,TEXT("P"),*P.ToString());C.SetString(S,TEXT("Size"),*FString::SanitizeFloat(J->SizeGoal));}TArray<FString> A;for(auto&n:Notes)A.Add(n.ToString());C.SetString(S,TEXT("Notes"),*FString::Join(A,TEXT("|")));C.SetString(S,TEXT("Play"),*FString::SanitizeFloat(Play));C.SetString(S,TEXT("Dive"),*FString::SanitizeFloat(BestDive));C.Write(F);}
void AStory::Load()
{
	if(FParse::Param(FCommandLine::Get(),TEXT("UGNoSave"))||(UBot::Active()&&!UBot::Saves))return;const FString F=FPaths::ProjectSavedDir()/(UBot::Active()?TEXT("underglass_bot.ini"):TEXT("underglass.ini"));if(!FPaths::FileExists(F))return;
	FConfigFile C;C.Read(F);const TCHAR*S=TEXT("Save");FString X;int n=0;for(int i=0;i<4;i++)if(C.GetString(S,*FString::Printf(TEXT("Done%d"),i),X)&&X=="1"){Done[i]=true;if(i<3)n++;}
	// put the house back the way it was left, without replaying the scenes
	if(Done[Can]){for(TActorIterator<ALeaf>It(GetWorld());It;++It)if(It->Grown<.01f)It->GrowTo=1;for(TActorIterator<ACan>It(GetWorld());It;++It){It->bSpilling=true;It->Water=0;It->Mesh->SetMassOverrideInKg(NAME_None,150);It->SetActorLocationAndRotation(FVector(1450,-250,280),FRotator(0,200,88),false,nullptr,ETeleportType::ResetPhysics);}}
	if(Done[Bell]){for(TActorIterator<AUGProp>It(GetWorld());It;++It)if(It->Pieces=="Cloche"){It->bBroken=true;It->SetActorHiddenInGame(true);It->SetActorEnableCollision(false);}for(TActorIterator<AFlower>It(GetWorld());It;++It)It->OpenTo=1;}
	if(Done[Pipe]){for(TActorIterator<AStandpipe>It(GetWorld());It;++It)It->Hits=3;for(TActorIterator<ABeetle>It(GetWorld());It;++It)It->Destroy();}
	Life=LifeGoal=Done[Finale]?1.f:n/3.f;if(n==3)FillT=20;if(C.GetString(S,TEXT("Play"),X))Play=FCString::Atof(*X);if(C.GetString(S,TEXT("Dive"),X))BestDive=FMath::Clamp(FCString::Atof(*X),0.f,10.f);if(C.GetString(S,TEXT("Notes"),X)){TArray<FString> A;X.ParseIntoArray(A,TEXT("|"));for(auto&a:A)Notes.Add(*a);}
	if(J.IsValid()){if(C.GetString(S,TEXT("Size"),X))J->SizeGoal=FMath::Clamp(FCString::Atof(*X),.6f,5.f);FVector P;if(C.GetString(S,TEXT("P"),X)&&P.InitFromString(X)&&P.Z>-3000)J->Place(P+FVector(0,0,30));}
	if(n>0)HintStep=6;
}

static struct FStoryBot{FStoryBot(){
	UBot::Reads().Add(TEXT("bubbles"),[](const UWorld*W)->double{auto*S=AStory::Get(W);return S?S->Bubbles:-1;});
	UBot::Reads().Add(TEXT("fellhints"),[](const UWorld*W)->double{auto*S=AStory::Get(W);return S?S->FellN:-1;});
	UBot::Reads().Add(TEXT("canwater"),[](const UWorld*W)->double{auto*S=AStory::Get(W);return S&&S->CanPool?S->CanPool->Fill:0;});
}} GStoryBot;
static FBotRead RDv(TEXT("dives"),[](const UWorld*W)->double{auto*S=AStory::Get(W);return S?S->Dives:0;});static FBotRead RDb(TEXT("bestdive"),[](const UWorld*W)->double{auto*S=AStory::Get(W);return S?S->BestDive:0;});static FBotRead RDl(TEXT("lastdive"),[](const UWorld*W)->double{auto*S=AStory::Get(W);return S?S->LastDive:0;});
