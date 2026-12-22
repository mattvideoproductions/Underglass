#include "Living.h"
#include "Jelly.h"
#include "Goo.h"
#include "Sound_.h"
#include "Underglass.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Async/ParallelFor.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/PlayerController.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
static float RR(float a,float b){return FMath::FRandRange(a,b);}
static UStaticMesh* SMesh(const FString&N){return LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Mesh/%s.%s"),*N,*N),nullptr,LOAD_NoWarn|LOAD_Quiet);}
static AJelly* Jel(const UObject*O){return Cast<AJelly>(UGameplayStatics::GetPlayerPawn(O,0));}
bool UGOutOfReach(const UObject*O,const FVector&P,float R)
{
	auto*J=Jel(O);UWorld*W=O?O->GetWorld():nullptr;if(!J||!W||FVector::DistSquared(J->Com(),P)<FMath::Square((double)R))return false;FVector Eye=J->Com();if(auto*PC=W->GetFirstPlayerController()){FRotator r;PC->GetPlayerViewPoint(Eye,r);}return FVector::DistSquared(Eye,P)>FMath::Square((double)R);
}
// ---- instances
AUGInstances::AUGInstances(){Ism=CreateDefaultSubobject<UInstancedStaticMeshComponent>("Ism");RootComponent=Ism;Ism->SetMobility(EComponentMobility::Static);}
void AUGInstances::OnConstruction(const FTransform&T){Super::OnConstruction(T);Ism->SetStaticMesh(Mesh);Ism->ClearInstances();Ism->AddInstances(Items,false);Ism->SetCollisionEnabled(bSolid?ECollisionEnabled::QueryAndPhysics:ECollisionEnabled::NoCollision);Ism->SetCastShadow(bShadow);if(!Tag.IsNone())Ism->ComponentTags={Tag};}
// ---- mushroom
AMushroom::AMushroom(){PrimaryActorTick.bCanEverTick=true;Mesh=CreateDefaultSubobject<UStaticMeshComponent>("Mesh");RootComponent=Mesh;Mesh->SetMobility(EComponentMobility::Movable);Mesh->SetGenerateOverlapEvents(false);Mesh->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);Light=CreateDefaultSubobject<UPointLightComponent>("Light");Light->SetupAttachment(Mesh);Light->SetIntensity(0);Light->SetAttenuationRadius(900);Light->SetLightColor(FLinearColor(.25f,1.f,.62f));Light->SetCastShadows(false);Light->SetSourceRadius(40);}
void AMushroom::BeginPlay(){Super::BeginPlay();Home=GetActorLocation();HomeR=GetActorQuat();const auto B=Mesh->Bounds;H=FMath::Max(60.f,(float)B.BoxExtent.Z*2);Light->SetRelativeLocation(FVector(0,0,H*.62f/GetActorScale3D().Z));Light->SetVisibility(bGlows);}
FVector AMushroom::SurfaceVelocity(const FVector&P)const{return FVector(LeanV.X*H,LeanV.Y*H,-DV);}
void AMushroom::Load(const FVector&P,const FVector&I,float Dt){Fz+=-I.Z;const FVector r=P-Home;LeanF+=FVector2D(I.X*H-I.Z*r.X*.9f,I.Y*H-I.Z*r.Y*.9f)/(H*H);bRest=false;}
void AMushroom::Struck(const FVector&P,const FVector&V,float S,bool F)
{
	Hit=FMath::Max(Hit,S);bRest=false;if(S>110)UGSound(this,"fungus_bend",P,FMath::Clamp(S/600.f,.2f,1.f));if(auto*G=AGoo::Get(GetWorld()))if(S>160)G->Dust(P,FVector::UpVector,S*.8f,FMath::Clamp((int)(S/26),6,26),26,bGlows?FLinearColor(.35f,.75f,.5f):FLinearColor(.46f,.33f,.20f));if(auto*L=ALitter::Get(GetWorld()))L->Gust(P,320,S*.5f);UGSound(this,"spore",P,FMath::Clamp(S/700,.2f,1.f));if(auto*J=Jel(this))if(J->Essence==EEssence::Glow&&bGlows)Glow=1;
}
void AMushroom::Tick(float Dt)
{
	Super::Tick(Dt);if(bGlows){Light->SetIntensity(FMath::FInterpTo(Light->Intensity,Glow>0?26000.f:1500.f,Dt,2.2f));Mesh->SetCustomPrimitiveDataFloat(4,FMath::Lerp(.12f,1.f,Glow));}
	if(bRest)return;Dt=FMath::Min(Dt,.033f);const float m=11,k=m*105,c=2*.16f*FMath::Sqrt(k*m);const float Max=H*.40f;
	for(int s=0;s<4;s++){const float h=Dt/4;float Fk=-k*D-c*DV;if(D>Max*.75f)Fk-=k*6*(D-Max*.75f);DV+=(Fk/m)*h+(Fz/m)/4;D+=DV*h;if(D>Max){D=Max;DV=FMath::Min(DV,0.f);}D=FMath::Max(D,-H*.12f);LeanV+=(-Lean*62.f-LeanV*2.4f)*h+LeanF*.055f/4;Lean+=LeanV*h;Lean=Lean.ClampAxes(-.5f,.5f);}
	Fz=0;LeanF=FVector2D::ZeroVector;
	// the throw: when a landed-on cap swings back up it takes the jelly with it
	if(Hit>240&&DV<-30&&D<H*.17f){if(auto*J=Jel(this))if(J->Body.Touching>0&&FVector::Dist2D(J->Com(),Home)<H*.9f){const FVector N=(HomeR.GetUpVector()+FVector(Lean.X,Lean.Y,0)).GetSafeNormal();const float V=FMath::Clamp(620.f+Hit*.62f,760.f,1650.f)*Bounce*(J->In.Jump?1.12f:1.f);const FVector Now=J->Vel();J->Kick(N*(V-FVector::DotProduct(Now,N)));UGSound(this,"boing",J->Com(),1);if(auto*G=AGoo::Get(GetWorld()))G->Burst(J->Com()-N*40,N,260,7,.5f,2.f,FVector::ZeroVector);}Hit=0;}
	if(Hit>0&&D<=0&&DV<0)Hit=0;
	SetActorLocationAndRotation(Home-FVector(0,0,D),FQuat(FVector(-Lean.Y,Lean.X,0).GetSafeNormal(),Lean.Size())*HomeR);Mesh->SetCustomPrimitiveDataFloat(3,D/GetActorScale3D().Z);Mesh->SetCustomPrimitiveDataFloat(5,D/H);
	if(FMath::Abs(D)<.15f&&FMath::Abs(DV)<1&&Lean.Size()<.002f&&LeanV.Size()<.01f){bRest=true;D=0;DV=0;}
}
// ---- leaf
ALeaf::ALeaf(){PrimaryActorTick.bCanEverTick=true;Root=CreateDefaultSubobject<USceneComponent>("Root");RootComponent=Root;Mesh=CreateDefaultSubobject<UStaticMeshComponent>("Mesh");Mesh->SetupAttachment(Root);Mesh->SetMobility(EComponentMobility::Movable);Mesh->SetGenerateOverlapEvents(false);Mesh->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);}
void ALeaf::BeginPlay(){Super::BeginPlay();HomeR=GetActorQuat();GrowTo=Grown;SetActorScale3D(FVector(FMath::Max(.05f,Grown)*FullScale));Mesh->SetVisibility(Grown>.06f);Mesh->SetCollisionEnabled(Grown>.5f?ECollisionEnabled::QueryAndPhysics:ECollisionEnabled::NoCollision);}
FVector ALeaf::SurfaceVelocity(const FVector&P)const{return FVector::CrossProduct(W,P-GetActorLocation());}
void ALeaf::Load(const FVector&P,const FVector&I,float Dt){Tq+=FVector::CrossProduct(P-GetActorLocation(),I);bRest=false;}
void ALeaf::Tick(float Dt)
{
	Super::Tick(Dt);if(FMath::Abs(Grown-GrowTo)>.002f){if(GrowTo>Grown&&FMath::Fmod(GetWorld()->GetTimeSeconds(),.42f)<Dt){UGSound(this,"thread_creak",GetActorLocation(),.9f,.6f);UGSound(this,"leaf_brush",GetActorLocation(),.7f);}Grown=FMath::FInterpConstantTo(Grown,GrowTo,Dt,.30f);const float e=1-FMath::Pow(1-Grown,2.4f);SetActorScale3D(FVector(FMath::Max(.05f,e)*FullScale));Mesh->SetVisibility(true);Mesh->SetCollisionEnabled(Grown>.5f?ECollisionEnabled::QueryAndPhysics:ECollisionEnabled::NoCollision);}
	if(bRest)return;Dt=FMath::Min(Dt,.033f);const float I=9.0e5f*FullScale*FullScale,k=I*46*Stiff,c=2*.17f*FMath::Sqrt(k*I);W+=Tq/I;Tq=FVector::ZeroVector;for(int s=0;s<3;s++){const float h=Dt/3;W+=(-Rot*k-W*c)/I*h;Rot+=W*h;}Rot=Rot.GetClampedToMaxSize(1.0f);const float a=Rot.Size();SetActorRotation(a>1e-5f?FQuat(Rot/a,a)*HomeR:HomeR);if(a<.0015f&&W.Size()<.004f){bRest=true;Rot=W=FVector::ZeroVector;}
}
// ---- flower
AFlower::AFlower(){PrimaryActorTick.bCanEverTick=true;Core=CreateDefaultSubobject<UStaticMeshComponent>("Core");RootComponent=Core;Core->SetMobility(EComponentMobility::Movable);Core->SetGenerateOverlapEvents(false);Core->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);Light=CreateDefaultSubobject<UPointLightComponent>("Light");Light->SetupAttachment(Core);Light->SetIntensity(0);Light->SetAttenuationRadius(1100);Light->SetLightColor(FLinearColor(.75f,.88f,1.f));Light->SetCastShadows(false);}
void AFlower::BeginPlay()
{
	Super::BeginPlay();Core->SetCollisionEnabled(ECollisionEnabled::QueryOnly);if(!Core->GetStaticMesh())Core->SetStaticMesh(SMesh("SM_FlowerCore"));OpenTo=Open;FString S;if(!FFileHelper::LoadFileToString(S,*(FPaths::ProjectContentDir()/TEXT("Data/flower.json"))))return;TArray<TSharedPtr<FJsonValue>> A;auto Rd=TJsonReaderFactory<>::Create(S);if(!FJsonSerializer::Deserialize(Rd,A))return;
	for(auto&v:A){auto o=v->AsObject();auto V=[&](const TCHAR*k){auto&a=o->GetArrayField(k);return FVector(a[0]->AsNumber(),a[1]->AsNumber(),a[2]->AsNumber());};const FVector P=V(TEXT("pos_m"))*100,R=V(TEXT("rot_euler_deg_xyz"));
		// Blender XYZ euler, right handed, to engine space (Y mirrored)
		const FQuat qx(FVector::ForwardVector,FMath::DegreesToRadians(R.X)),qy(FVector::RightVector,FMath::DegreesToRadians(R.Y)),qz(FVector::UpVector,FMath::DegreesToRadians(R.Z));const FQuat q=qz*qy*qx;const FQuat e(-q.X,q.Y,-q.Z,q.W);double sc=1;if(!o->TryGetNumberField(TEXT("scale"),sc)){const TArray<TSharedPtr<FJsonValue>>*sa;if(o->TryGetArrayField(TEXT("scale"),sa))sc=(*sa)[0]->AsNumber();}
		auto*C=NewObject<UStaticMeshComponent>(this);C->SetStaticMesh(SMesh(o->GetStringField(TEXT("mesh"))));C->SetupAttachment(Core);C->SetCollisionEnabled(ECollisionEnabled::QueryOnly);C->SetGenerateOverlapEvents(false);C->SetCollisionResponseToAllChannels(ECR_Ignore);C->RegisterComponent();const FTransform T(e,FVector(P.X,-P.Y,P.Z),FVector(sc));C->SetRelativeTransform(T);Petals.Add(C);Rest.Add(T);}
	Tick(0);
}
void AFlower::Shed(int32 I,const FVector&V){auto*C=Petals[I].Get();if(!C||!C->IsVisible())return;if(auto*L=ALitter::Get(GetWorld()))L->Add(3+(I%3),C->GetComponentTransform(),V,FMath::VRand()*RR(2,7));C->SetVisibility(false);UGSound(this,"petal",C->GetComponentLocation(),.6f);}
void AFlower::Struck(const FVector&P,const FVector&V,float S,bool F){BV+=FVector2D(V)*.09f;if(Cool>0||S<150)return;Cool=.12f;int n=FMath::Clamp((int)(S/170),1,6);TArray<int32> Ix;for(int i=0;i<Petals.Num();i++)if(Petals[i]->IsVisible())Ix.Add(i);Ix.Sort([&](int a,int b){return FVector::DistSquared(Petals[a]->Bounds.Origin,P)<FVector::DistSquared(Petals[b]->Bounds.Origin,P);});for(int i=0;i<FMath::Min(n,Ix.Num());i++)Shed(Ix[i],V*RR(.25f,.6f)+FVector(RR(-60,60),RR(-60,60),RR(40,190)));if(auto*G=AGoo::Get(GetWorld()))G->Dust(P,FVector::UpVector,S*.5f,8,16,FLinearColor(.8f,.62f,.16f));}
void AFlower::Load(const FVector&P,const FVector&I,float Dt){BV+=FVector2D(-I.X,-I.Y)*.0f+FVector2D(I)*.0006f;}
void AFlower::Tick(float Dt)
{
	Super::Tick(Dt);Cool-=Dt;auto*J=Jel(this);if(J&&bWakesWithGlow&&OpenTo<.5f&&J->Essence==EEssence::Glow&&FVector::Dist(J->Com(),Core->Bounds.Origin)<520){OpenTo=1;UGSound(this,"bloom",Core->Bounds.Origin,1);}
	Open=FMath::FInterpTo(Open,OpenTo,Dt,1.1f);Light->SetIntensity(bWakesWithGlow?Open*30000:0);Light->SetWorldLocation(Core->Bounds.Origin+FVector(0,0,Core->Bounds.BoxExtent.Z*.8f));
	Dt=FMath::Min(Dt,.033f);if(J){const FVector d=Core->Bounds.Origin-J->Com();const float l=d.Size();const float R=Core->Bounds.SphereRadius*.75f+50;if(l<R&&J->Vel().Size()>60){BV+=FVector2D(d.GetSafeNormal()*(R-l)*9*Dt*FMath::Min(1.5f,J->Vel().Size()/400));if(J->Vel().Size()>330&&Cool<=0&&l<R*.8f)Struck(J->Com(),J->Vel(),J->Vel().Size()*.7f,false);}}
	BV+=(-B*70.f-BV*3.f)*Dt;B+=BV*Dt;B=B.ClampAxes(-120,120);Core->SetCustomPrimitiveDataFloat(0,B.X);Core->SetCustomPrimitiveDataFloat(1,B.Y);
	const bool Out=UGOutOfReach(this,Core->Bounds.Origin);
	for(int i=0;i<Petals.Num();i++){if(!Petals[i]->IsVisible())continue;FTransform T=Rest[i];const FVector P=T.GetLocation();const FVector X=T.GetRotation().GetForwardVector();FVector Side=FVector::CrossProduct(X,FVector::UpVector).GetSafeNormal();const float shut=(1-Open);const float up=FMath::Asin(FMath::Clamp((float)X.Z,-1.f,1.f));T.SetRotation(FQuat(Side,(UE_HALF_PI*.93f-up)*shut)*T.GetRotation());const float s=1.f;T.SetLocation(P+FVector(B.X,B.Y,-B.SizeSquared()*.0016f)*s/GetActorScale3D().Z);const float fl=FMath::Sin(GetWorld()->GetTimeSeconds()*1.7f+i)*.012f+BV.Size()*.0004f*FMath::Sin(GetWorld()->GetTimeSeconds()*23+i*2);T.SetRotation(FQuat(Side,fl)*T.GetRotation());if(Out){const FTransform Now=Petals[i]->GetRelativeTransform();if(Now.GetRotation().AngularDistance(T.GetRotation())<.003f&&FVector::DistSquared(Now.GetLocation(),T.GetLocation())*FMath::Square(GetActorScale3D().Z)<.25f)continue;}Petals[i]->SetRelativeTransform(T);}
}
// ---- litter
ALitter*ALitter::Get(const UWorld*W){for(TActorIterator<ALitter>It(W);It;++It)return *It;return nullptr;}
ALitter::ALitter(){PrimaryActorTick.bCanEverTick=true;RootComponent=CreateDefaultSubobject<USceneComponent>("Root");}
void ALitter::BeginPlay()
{
	Super::BeginPlay();for(const TCHAR*N:{TEXT("SM_DeadLeafA"),TEXT("SM_DeadLeafB"),TEXT("SM_DeadLeafC"),TEXT("SM_FlowerPetal_A"),TEXT("SM_FlowerPetal_B"),TEXT("SM_FlowerPetal_C")}){auto*M=SMesh(N);if(!M)M=SMesh("SM_DeadLeafA");Meshes.Add(M);auto*I=NewObject<UInstancedStaticMeshComponent>(this);I->SetupAttachment(RootComponent);I->SetStaticMesh(M);I->SetCollisionEnabled(ECollisionEnabled::NoCollision);I->RegisterComponent();Isms.Add(I);}
	int k=0;for(auto&L:Leaves)Add(k++%3,L,FVector::ZeroVector,FVector::ZeroVector);for(auto&t:T){t.Sleep=true;}
}
void ALitter::Add(int32 K,const FTransform&X,const FVector&V,const FVector&W){if(!Isms.IsValidIndex(K)||T.Num()>700)return;FThin t;t.P=X.GetLocation();t.Q=X.GetRotation();t.S=X.GetScale3D();t.V=V;t.W=W;t.Kind=K;t.Idx=Isms[K]->AddInstance(X,true);t.Sleep=false;T.Add(t);}
void ALitter::Gust(const FVector&P,float R,float Pow){for(auto&t:T){const FVector d=t.P-P;const float l=d.Size();if(l<R){const float k=(1-l/R)*Pow;t.V+=(d.GetSafeNormal()+FVector(0,0,.55f))*k*.55f;t.W+=FMath::VRand()*k*.018f;t.Sleep=false;t.Still=0;}}}
void ALitter::Tick(float Dt)
{
	Super::Tick(Dt);const double t0=FPlatformTime::Seconds();if(!J.IsValid()){J=Jel(this);if(J.IsValid())J->OnEvent.AddLambda([this](const FJellyEvent&E){if(E.Kind==FJellyEvent::Splat||E.Kind==FJellyEvent::Launch)Gust(E.P,150+E.Power*.28f,E.Power*.62f);});return;}
	Dt=FMath::Min(Dt,.033f);const FVector C=J->Com(),JV=J->Vel();const float JR=50*J->Size;FCollisionQueryParams Q(SCENE_QUERY_STAT(Litter),false,this);UWorld*W=GetWorld();
	ParallelFor(T.Num(),[&](int32 i){FThin&t=T[i];const FVector d=t.P-C;const float l=d.Size();const float reach=JR+90;if(l<reach){const float sp=JV.Size();if(sp>70||l<JR+14){t.Sleep=false;t.Still=0;const float k=1-FMath::Max(0.f,l-JR)/90.f;t.V+=(JV*3.4f*k+d.GetSafeNormal()*sp*2.2f*k+FVector(0,0,sp*1.5f*k))*Dt;t.W+=FVector::CrossProduct(d.GetSafeNormal(),JV)*.0004f*k;if(l<JR+10)t.P+=d.GetSafeNormal()*(JR+10-l)*.6f;}}
		if(t.Sleep)return;const FVector N=t.Q.GetUpVector();const float vn=FVector::DotProduct(t.V,N);t.V.Z-=980*Dt;t.V-=N*vn*(1-FMath::Exp(-FMath::Abs(vn)*.020f*Dt-5.5f*Dt));t.V*=FMath::Exp(-.35f*Dt); // broad side drags, edge slices
		t.W+=FVector::CrossProduct(N,t.V)*.0105f*vn*.02f*Dt*8;t.W*=FMath::Exp(-1.5f*Dt);t.W=t.W.GetClampedToMaxSize(16);
		const FVector Nx=t.P+t.V*Dt;FHitResult H;if(W->LineTraceSingleByChannel(H,t.P+FVector(0,0,6),Nx-FVector(0,0,3),ECC_GameTraceChannel1,Q)){const FVector n=H.ImpactNormal;t.P=H.ImpactPoint+n*2.5f;const float v=FVector::DotProduct(t.V,n);if(v<0)t.V-=n*v*1.08f;t.V*=FMath::Exp(-7*Dt);const FVector up=N*(FVector::DotProduct(N,n)<0?-1:1);t.W+=FVector::CrossProduct(up,n)*26*Dt;t.W*=FMath::Exp(-6*Dt);if(t.V.Size()<9&&t.W.Size()<.35f){t.Still+=Dt;if(t.Still>.5f)t.Sleep=true;}else t.Still=0;}else t.P=Nx;
		const float a=t.W.Size()*Dt;if(a>1e-5f)t.Q=(FQuat(t.W.GetSafeNormal(),a)*t.Q).GetNormalized();},T.Num()<64);
	Awake=0;for(auto&t:T)if(!t.Sleep||t.Still>0){Awake++;Isms[t.Kind]->UpdateInstanceTransform(t.Idx,FTransform(t.Q,t.P,t.S),true,false,true);if(t.Sleep)t.Still=0;}Ms=(FPlatformTime::Seconds()-t0)*1000;
}
// ---- props
AUGProp::AUGProp(){Mesh=CreateDefaultSubobject<UStaticMeshComponent>("Mesh");RootComponent=Mesh;Mesh->SetMobility(EComponentMobility::Movable);Mesh->SetGenerateOverlapEvents(false);Mesh->SetCollisionProfileName("PhysicsActor");Mesh->SetNotifyRigidBodyCollision(true);Mesh->SetGenerateOverlapEvents(false);}
void AUGProp::OnConstruction(const FTransform&T){Super::OnConstruction(T);Mesh->SetCollisionResponseToChannel(ECC_GameTraceChannel1,ECR_Block);Mesh->SetCollisionResponseToChannel(ECC_Camera,Mesh->Bounds.SphereRadius<460?ECR_Ignore:ECR_Block);if(!bFixed){Mesh->SetSimulatePhysics(true);Mesh->SetMassOverrideInKg(NAME_None,Mass,true);Mesh->BodyInstance.bStartAwake=false;Mesh->SetAngularDamping(.35f);Mesh->SetLinearDamping(.08f);}else Mesh->SetSimulatePhysics(false);}
void AUGProp::BeginPlay(){Super::BeginPlay();if(!Pieces.IsEmpty())for(int i=0;i<40;i++){auto*M=SMesh(FString::Printf(TEXT("SM_Frac%s_%02d"),*Pieces,i));if(!M)break;Keep.Add(M);}Mesh->SetGenerateOverlapEvents(false);Mesh->BodyInstance.SleepFamily=ESleepFamily::Custom;Mesh->BodyInstance.CustomSleepThresholdMultiplier=12;Mesh->BodyInstance.UpdatePhysicsFilterData();if(!bFixed&&Mesh->IsSimulatingPhysics()){Mesh->RecreatePhysicsState();Mesh->SetMassOverrideInKg(NAME_None,Mass,true);Mesh->PutAllRigidBodiesToSleep();}Mesh->OnComponentHit.AddDynamic(this,&AUGProp::OnHit);}
void AUGProp::OnHit(UPrimitiveComponent*Me,AActor*O,UPrimitiveComponent*OC,FVector I,const FHitResult&H)
{
	if(bFixed||!Mesh->IsSimulatingPhysics())return;const float S=I.Size()/FMath::Max(1.f,Mesh->GetMass());const float t=GetWorld()->GetTimeSeconds();if(t<1.5f)return;float Rel=Mesh->GetPhysicsLinearVelocity().Size();if(OC&&OC->IsSimulatingPhysics())Rel=FMath::Max(Rel,(float)OC->GetPhysicsLinearVelocity().Size());if(BreakSpeed>0&&!bOnlyFrostBreaks&&t>3&&Rel>330&&S>BreakSpeed){Shatter(H.ImpactPoint,Mesh->GetPhysicsLinearVelocity(),S);return;}
	if(S>70&&t-LastHit>.11f){LastHit=t;if(auto*G=AGoo::Get(GetWorld()))G->Dust(H.ImpactPoint,H.ImpactNormal,S*.8f,FMath::Clamp((int)(S/45*FMath::Clamp(Mass/30.f,.4f,2.f)),2,14),FMath::Clamp(12+Mass*.25f,14.f,42.f));UGSound(this,*FString::Printf(TEXT("thud_%s"),*Stuff.ToString()),H.ImpactPoint,FMath::Clamp(S/500,.1f,1.f),FMath::Clamp(1.35f-Mass*.006f,.65f,1.4f));if(auto*L=ALitter::Get(GetWorld()))if(Mass>20)L->Gust(H.ImpactPoint,200,S*.4f);}
}
void AUGProp::Struck(const FVector&P,const FVector&V,float S,bool F){if(BreakSpeed<=0||bBroken)return;const float eff=S*(F?1.9f:.75f);if((!bOnlyFrostBreaks||F)&&eff>BreakSpeed)Shatter(P,V,S);}
void AUGProp::Shatter(const FVector&P,const FVector&V,float Sp)
{
	if(bBroken||Pieces.IsEmpty())return;bBroken=true;const FTransform T=GetActorTransform();const FVector Base=bFixed?FVector::ZeroVector:Mesh->GetPhysicsLinearVelocity();Mesh->SetSimulatePhysics(false);Mesh->SetVisibility(false);Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	for(int i=0;i<40;i++){auto*M=SMesh(FString::Printf(TEXT("SM_Frac%s_%02d"),*Pieces,i));if(!M)break;auto*C=NewObject<UStaticMeshComponent>(this);C->SetStaticMesh(M);C->SetMobility(EComponentMobility::Movable);C->SetGenerateOverlapEvents(false);C->SetWorldTransform(T);C->SetCollisionProfileName("PhysicsActor");C->SetCollisionResponseToChannel(ECC_GameTraceChannel1,ECR_Block);C->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);C->RegisterComponent();C->SetSimulatePhysics(true);const FVector c=C->Bounds.Origin;const float m=FMath::Max(.6f,Mass*(float)(C->Bounds.BoxExtent.X*C->Bounds.BoxExtent.Y*C->Bounds.BoxExtent.Z)/FMath::Max(1.f,(float)(Mesh->Bounds.BoxExtent.X*Mesh->Bounds.BoxExtent.Y*Mesh->Bounds.BoxExtent.Z))*4);C->SetMassOverrideInKg(NAME_None,m,true);const FVector d=(c-P);const float l=FMath::Max(20.f,(float)d.Size());C->SetPhysicsLinearVelocity(Base+d/l*FMath::Min(520.f,Sp*.75f)*FMath::Exp(-l/330)+V*.32f*FMath::Exp(-l/200)+FVector(0,0,60));C->SetPhysicsAngularVelocityInRadians(FMath::VRand()*RR(.5f,5.f)*FMath::Exp(-l/300));}
	if(auto*G=AGoo::Get(GetWorld()))G->Dust(P,FVector::UpVector,Sp*.8f,18,36,Stuff=="glass"?FLinearColor(.6f,.6f,.6f):FLinearColor(.55f,.30f,.18f));if(auto*L=ALitter::Get(GetWorld()))L->Gust(P,380,Sp*.5f);UGSound(this,*FString::Printf(TEXT("break_%s"),*Stuff.ToString()),P,1);OnBroke.Broadcast(this);
}
