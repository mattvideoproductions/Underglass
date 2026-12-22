#include "Jelly.h"
#include "Critter.h"
#include "Foes.h"
#include "Friends.h"
#include "Engine/OverlapResult.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Underglass.h"
#include "Hold.h"
#include "Bot.h"
#include "Sound_.h"
#include "ProceduralMeshComponent.h"
#include "Camera/CameraComponent.h"
#include "Components/SphereComponent.h"
#include "Components/DecalComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/VolumeTexture.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "TextureResource.h"
#include "RenderingThread.h"
#include "RHICommandList.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "Async/ParallelFor.h"
#include "Async/Async.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Goo.h"
#include "Living.h"
#include "Wet.h"
#include "Story.h"
#include "UGHud.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Kismet/GameplayStatics.h"
using Gel::V3;
static FORCEINLINE FVector F(const V3&a){return FVector(a.x,a.y,a.z);} static FORCEINLINE V3 G(const FVector&a){return V3((float)a.X,(float)a.Y,(float)a.Z);}
// the glasshouse (Tools/ue_world.py): walls at x 9900 and y 5800, floor -2800, roof from 4000 at the eaves to 7800 at the ridge
static int32 GRescues=0;
static bool InHouse(const FVector&P){return FMath::Abs(P.X)<10000&&FMath::Abs(P.Y)<5900&&P.Z>-3400&&P.Z<4060+3800*FMath::Max(0.f,1-FMath::Abs((float)P.Y)/5800);}
static const int32 DataW=64; // jelly data texture: 0..47 bubbles, 48.. eyes, 52 centre, 53..55 held things

AJelly::AJelly()
{
	PrimaryActorTick.bCanEverTick=true; PrimaryActorTick.TickGroup=TG_PrePhysics; AutoPossessPlayer=EAutoReceiveInput::Disabled;
	Probe=CreateDefaultSubobject<USphereComponent>("Probe");Probe->InitSphereRadius(46);Probe->SetCollisionEnabled(ECollisionEnabled::QueryOnly);Probe->SetCollisionObjectType(ECC_Pawn);Probe->SetCollisionResponseToAllChannels(ECR_Overlap);Probe->SetCollisionResponseToChannel(ECC_GameTraceChannel1,ECR_Ignore);Probe->SetCollisionResponseToChannel(ECC_Visibility,ECR_Ignore);Probe->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);Probe->SetGenerateOverlapEvents(true);RootComponent=Probe;
	auto Mk=[&](const TCHAR*N){auto*M=CreateDefaultSubobject<UProceduralMeshComponent>(N);M->SetupAttachment(RootComponent);M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->bUseAsyncCooking=true;return M;};
	Skin=Mk(TEXT("Skin"));Skin->SetCastShadow(false);Skin->bAffectDistanceFieldLighting=false;
	Shade=Mk(TEXT("Shade"));Shade->SetCastShadow(true);Shade->bCastHiddenShadow=true;Shade->SetHiddenInGame(true);Shade->bAffectDistanceFieldLighting=false;
	Caustic=CreateDefaultSubobject<UDecalComponent>("Caustic");Caustic->SetupAttachment(RootComponent);Caustic->SetUsingAbsoluteLocation(true);Caustic->SetUsingAbsoluteRotation(true);Caustic->DecalSize=FVector(170,90,90);
	Contact=CreateDefaultSubobject<UDecalComponent>("Contact");Contact->SetupAttachment(RootComponent);Contact->SetUsingAbsoluteLocation(true);Contact->SetUsingAbsoluteRotation(true);Contact->DecalSize=FVector(150,170,170);Contact->SortOrder=-1;
	Arc=CreateDefaultSubobject<UInstancedStaticMeshComponent>("Arc");Arc->SetupAttachment(RootComponent);Arc->SetUsingAbsoluteLocation(true);Arc->SetUsingAbsoluteRotation(true);Arc->SetCollisionEnabled(ECollisionEnabled::NoCollision);Arc->SetCastShadow(false);
	Cam=CreateDefaultSubobject<UCameraComponent>("Cam");Cam->SetupAttachment(RootComponent);Cam->SetUsingAbsoluteLocation(true);Cam->SetUsingAbsoluteRotation(true);Cam->SetFieldOfView(60);
}
void AJelly::BeginPlay()
{
	Super::BeginPlay();
	TArray<uint8> D; if(!FFileHelper::LoadFileToArray(D,*(FPaths::ProjectContentDir()/TEXT("Data/gel.bin")))||!Body.Load(D.GetData(),D.Num())){UE_LOG(LogUG,Error,TEXT("gel.bin missing"));return;}
	Body.Parallel=[](int N,const std::function<void(int)>&Fn){ParallelFor(N,[&](int32 i){Fn(i);},N<3);};
	PostTick=FWorldDelegates::OnWorldPostActorTick.AddWeakLambda(this,[this](UWorld*Wd,ELevelTick,float){if(Wd==GetWorld())FinishField();});
	Body.Reset(G(GetActorLocation()));Safe=GetActorLocation();View.X=GetActorRotation().Yaw;FaceYaw=FaceWant=View.X;
	// bubbles live in tets, so they ride the deformation exactly
	FRandomStream Rs(77); for(int i=0;i<48;i++){FBub b;float s=0;for(int k=0;k<4;k++){b.B[k]=-FMath::Loge(Rs.FRandRange(.02f,1));s+=b.B[k];}for(float&q:b.B)q/=s;V3 p;int tries=0;do{b.T=Rs.RandHelper(Body.NT);p=V3();for(int k=0;k<4;k++)p+=Body.Rest[Body.Tet[b.T*4+k]]*b.B[k];}while((Gel::Len(p)>.86f||(p.z<-.2f&&Rs.FRand()<.4f))&&++tries<60);b.R=.45f+2.1f*FMath::Pow(Rs.FRand(),3.2f);Bubs.Add(b);}
	Body.Skin(SkP,SkN);const int n=Body.NK;MP.SetNum(n);MN.SetNum(n);UV.SetNum(n);Col.Init(FLinearColor::White,n);Tan.Init(FProcMeshTangent(1,0,0),n);Tri.SetNum(Body.NKT*3);
	// engine front faces are clockwise
	for(int t=0;t<Body.NKT;t++){Tri[t*3]=Body.SkinTri[t*3];Tri[t*3+1]=Body.SkinTri[t*3+2];Tri[t*3+2]=Body.SkinTri[t*3+1];}
	for(int i=0;i<n;i++){V3 r=Gel::Norm(SkP[i]-Body.Com);MP[i]=F(SkP[i]-Body.Com);MN[i]=F(SkN[i]);UV[i]=FVector2D(FMath::Atan2(r.y,r.x)/UE_TWO_PI,r.z*.5f+.5f);Col[i]=FLinearColor(r.x*.5f+.5f,r.y*.5f+.5f,r.z*.5f+.5f,1);}
	Skin->CreateMeshSection_LinearColor(0,MP,Tri,MN,UV,Col,Tan,false);Shade->CreateMeshSection_LinearColor(0,MP,Tri,MN,UV,Col,Tan,false);
	const int N=36;FieldTex=UVolumeTexture::CreateTransient(N,N,N,PF_R16F);FieldTex->SRGB=false;FieldTex->Filter=TF_Bilinear;FieldTex->AddressMode=TA_Clamp;FieldTex->NeverStream=true;FieldTex->UpdateResource();
	DataTex=UTexture2D::CreateTransient(DataW,1,PF_A32B32G32R32F);DataTex->SRGB=false;DataTex->Filter=TF_Nearest;DataTex->NeverStream=true;DataTex->UpdateResource();
	if(UMaterialInterface*M=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Jelly/M_Jelly.M_Jelly"))){Mat=UMaterialInstanceDynamic::Create(M,this);Mat->SetTextureParameterValue("Field",FieldTex);Mat->SetTextureParameterValue("Data",DataTex);Mat->SetScalarParameterValue("FieldN",N);Skin->SetMaterial(0,Mat);}else UE_LOG(LogUG,Error,TEXT("M_Jelly missing"));
	if(UMaterialInterface*M=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Jelly/M_JellyShade.M_JellyShade")))Shade->SetMaterial(0,M);
	if(UStaticMesh*S=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere")))Arc->SetStaticMesh(S); if(UMaterialInterface*M=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Jelly/M_Arc.M_Arc")))Arc->SetMaterial(0,M);
	for(TActorIterator<ADirectionalLight>It(GetWorld());It;++It){Sun=*It;break;}
	if(!AGoo::Get(GetWorld()))GetWorld()->SpawnActor<AGoo>();
	if(!AHold::Get(GetWorld()))GetWorld()->SpawnActor<AHold>();
	if(!AWet::Get(GetWorld()))GetWorld()->SpawnActor<AWet>();
	if(!ALitter::Get(GetWorld()))GetWorld()->SpawnActor<ALitter>();
	Field.N=36;Field.Parallel=[](int N,const std::function<void(int)>&Fn){ParallelFor(N,[&](int32 i){Fn(i);});};UpdateField();
	if(UMaterialInterface*M=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Jelly/M_Caustic.M_Caustic"))){CausticMat=UMaterialInstanceDynamic::Create(M,this);Caustic->SetDecalMaterial(CausticMat);}
	if(UMaterialInterface*M=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Jelly/M_Contact.M_Contact"))){ContactMat=UMaterialInstanceDynamic::Create(M,this);Contact->SetDecalMaterial(ContactMat);}
}
void AJelly::EndPlay(const EEndPlayReason::Type R){FWorldDelegates::OnWorldPostActorTick.Remove(PostTick);if(bField)FieldJob.Wait();bField=false;Super::EndPlay(R);}
void AJelly::Emit(FJellyEvent::EKind K,const FVector&P,const FVector&N,float Pow){FJellyEvent e{K,P,N,Pow};Events.Add(e);OnEvent.Broadcast(e);}
// the glass and brick are solid everywhere, also where two pieces of them do not quite meet: Pip squashes against the line of the wall instead of slipping out between
void AJelly::Contain()
{
	const FVector C=Com();if(FMath::Abs(C.X)<9400&&FMath::Abs(C.Y)<4300&&C.Z<4900)return;if(FMath::Abs(C.X)>10250||FMath::Abs(C.Y)>6150)return;
	const Gel::V3 Ry(0,.548f,.8365f),Rn(0,-.548f,.8365f);const float Rd=7860*.8365f;auto Hold=[&](int i,const Gel::V3&n,float d){const float e=Gel::Dot(Body.X[i],n)-d;if(e<=0)return;Body.X[i]-=n*e;const float v=Gel::Dot(Body.V[i],n);if(v>0)Body.V[i]-=n*v;};
	for(int i=0;i<(int)Body.X.size();i++){Hold(i,Gel::V3(0,1,0),5840);Hold(i,Gel::V3(0,-1,0),5840);Hold(i,Gel::V3(1,0,0),9940);Hold(i,Gel::V3(-1,0,0),9940);Hold(i,Ry,Rd);Hold(i,Rn,Rd);}
}
void AJelly::Place(const FVector&P){Body.Reset(G(P));if(InHouse(P))Safe=P;bCamInit=false;SetActorLocation(P);Melt=0;}
void AJelly::Kick(const FVector&D){Body.ReleaseAnchors();Body.Impulse(G(D));SinceJump=0;}
void AJelly::Hurt(const FVector&From,float Pow){FVector d=(Com()-From).GetSafeNormal2D();Pow/=FMath::Max(.7f,FMath::Pow(Size,1.2f));
	// a blow knocks water out of you. It lies around for a while and can be drunk again
	if(auto*S=AStory::Get(GetWorld()))if(S->Dew){const float Lose=FMath::Min(SizeGoal-FMath::Max(.95f,SizeGoal*.86f),.03f+Pow*.00010f);/* a knock costs a mouthful, never the whole climb */if(Lose>.01f){const int n=FMath::Clamp((int)(Lose/.03f),2,7);const float r=12*FMath::Pow(Lose/n/.0105f,1/1.5f);SizeGoal-=Lose;for(int i=0;i<n;i++)S->Dew->Spill(Com()+FVector(0,0,30*Size),d*Pow*.4f+FVector(FMath::FRandRange(-230.f,230.f),FMath::FRandRange(-230.f,230.f),FMath::FRandRange(240.f,430.f)),r,1.f);}}
	if(auto*S=AStory::Get(GetWorld()))S->Note(TEXT("spilt"),TEXT("Oof! That knocked the dew right out of me! Quick, roll over the drops and slurp them back up!"));
	Kick(d*Pow+FVector(0,0,Pow*.6f));Emit(FJellyEvent::Hurt,From,d,Pow);}

// nothing in there to fire? then the click is a finger
void AJelly::Poke()
{
	const FVector C=Com(),D=(C-CamPos).GetSafeNormal();const FVector Rt=FVector::CrossProduct(D,FVector::UpVector).GetSafeNormal(),U=FVector::CrossProduct(Rt,D);const float R=50*Size;const FVector At=C-D*R*.9f+Rt*FMath::FRandRange(-.45f,.45f)*R+U*FMath::FRandRange(-.1f,.5f)*R;
	const V3 a=G(At),d=G(D);V3 Net(0,0,0);float Wm=0;const float Rr=R*.62f;for(int i=0;i<(int)Body.X.size();i++){const V3 q=Body.X[i]-a;const float w=FMath::Exp(-Gel::Dot(q,q)/(Rr*Rr));const V3 dv=d*(w*1050.f);Body.V[i]=Body.V[i]+dv;Net=Net+dv;Wm+=1;}
	Net=Net*(.82f/FMath::Max(1.f,Wm));for(auto&v:Body.V)v=v-Net; // a dent and a wobble, not a shove
	Idle=2;Blink=1;BlinkT=.10f;Wobble=FMath::Max(Wobble,.55f);const double t=GetWorld()->GetTimeSeconds();Pokes=t-PokeAt<2.5?Pokes+1:1;PokeAt=t;PokeAll++;UGSound(this,"boing",At,.35f,FMath::Min(1.9f,.95f+.06f*Pokes+FMath::FRandRange(-.05f,.05f)));if(Pokes%3==0)UGSound(this,"splat_soft",At,.25f,1.4f);
	if(auto*S=AStory::Get(GetWorld())){static const TCHAR*const L[]={TEXT("Hehehe! Hey! That tickles!"),TEXT("Stop it! Hehe! Actually, don't stop."),TEXT("I'm going to wobble right off this thing!"),TEXT("You know there's a whole glasshouse out there, right?"),TEXT("Boing. Boing. Boing. I could do this all day.")};
		if(Pokes==3||(Pokes>3&&Pokes%6==0)){if(Pokes==3&&!S->Notes.Contains("poke"))S->Notes.Add("poke");S->NoteText=L[PokeLine++%5];S->NoteT=4.5f;UGSound(this,"pop_up",C,.5f);}
		if(Pokes==15){Kick(FVector(0,0,430));UGSound(this,"boing",C,.9f,1.5f);}}
}
void AJelly::ReadInput()
{
	In=FJellyIntent();APlayerController*C=Cast<APlayerController>(GetController());const AUGHud*Hud=C?Cast<AUGHud>(C->GetHUD()):nullptr;
	// a menu counts as locked too (the cinema clears the flag each frame). The click that closes it must not also fire, nor an old jump release
	if(!C||bInputLocked||(Hud&&Hud->Page!=AUGHud::Play)){bWasSpace=false;bWasFire=true;return;}
	auto K=[&](FKey k){return C->IsInputKeyDown(k);};auto A=[&](FKey k){return C->GetInputAnalogKeyState(k);};
	In.Move=FVector2D((K(EKeys::W)||K(EKeys::Up))-(K(EKeys::S)||K(EKeys::Down)),(K(EKeys::D)||K(EKeys::Right))-(K(EKeys::A)||K(EKeys::Left)));
	FVector2D st(A(EKeys::Gamepad_LeftY),A(EKeys::Gamepad_LeftX));if(st.Size()>.18f)In.Move+=st;if(In.Move.Size()>1)In.Move.Normalize();
	float mx=0,my=0;C->GetInputMouseDelta(mx,my);In.Look=FVector2D(mx,my*(AUGHud::InvertY?-1.f:1.f))*AUGHud::Sens*4.f;FVector2D rs(A(EKeys::Gamepad_RightX),A(EKeys::Gamepad_RightY));if(rs.Size()>.15f)In.Look+=FVector2D(rs.X*FMath::Abs(rs.X),rs.Y*FMath::Abs(rs.Y))*190.f*GetWorld()->GetDeltaSeconds();
	In.Wheel=(C->WasInputKeyJustPressed(EKeys::MouseScrollUp)?1.f:0.f)-(C->WasInputKeyJustPressed(EKeys::MouseScrollDown)?1.f:0.f);
	In.Jump=K(EKeys::SpaceBar)||K(EKeys::Gamepad_FaceButton_Bottom);In.JumpUp=bWasSpace&&!In.Jump;bWasSpace=In.Jump;
	In.Aim=K(EKeys::RightMouseButton)||A(EKeys::Gamepad_LeftTriggerAxis)>.4f;{const bool Rt=A(EKeys::Gamepad_RightTriggerAxis)>.4f;In.Catch=K(EKeys::E)||(Rt&&!In.Aim);const bool f=K(EKeys::LeftMouseButton)||(Rt&&In.Aim);In.Fire=f&&!bWasFire;bWasFire=f;}In.Clench=K(EKeys::R)||K(EKeys::Gamepad_RightShoulder);In.Puddle=K(EKeys::Q)||K(EKeys::Gamepad_LeftShoulder);In.Reset=C->WasInputKeyJustPressed(EKeys::BackSpace);
	if(In.Aim&&C->IsInputKeyDown(EKeys::Gamepad_DPad_Up))In.Wheel+=.1f;if(In.Aim&&C->IsInputKeyDown(EKeys::Gamepad_DPad_Down))In.Wheel-=.1f;
}
FVector AJelly::LaunchVelocity() const
{
	const float P=700.f*FMath::Pow(Size,.35f)*FMath::Lerp(1.55f,2.45f,AimPower);return FRotator(FMath::Clamp(View.Y+34.f,-20.f,82.f),View.X,0).Vector()*P;
}
void AJelly::Verbs(float Dt)
{
	auto&P=Body.P;auto&D=Body.D;
	View.X=FRotator::NormalizeAxis(View.X+In.Look.X);View.Y=FMath::Clamp(View.Y+In.Look.Y,-78.,62.);
	if(In.Wheel!=0){if(In.Aim)AimPower=FMath::Clamp(AimPower+In.Wheel*.08f,0.f,1.f);else Zoom=FMath::Clamp(Zoom-In.Wheel*60.f,230.f,1500.f);}
	if(In.Reset)Place(Safe);
	if(In.Fire&&!In.Aim)if(auto*Hl=AHold::Get(GetWorld()))if(!Hl->Items.Num())Poke();
	if(In.Fire)if(auto*Hl=AHold::Get(GetWorld()))Hl->Fire(Hl->FireVelocity(this)*(In.Aim?1.f:.45f));
	SinceJump+=Dt;const bool Touch=Body.Touching>0;Coyote=Touch&&SinceJump>.12f?.12f:FMath::Max(0.f,Coyote-Dt);bGrounded=Coyote>0;AirTime=Touch?0:AirTime+Dt;
	const FVector N=Up(),V=Vel();const FRotationMatrix Yaw(FRotator(0,View.X+CamYaw,0));FVector Wish=Yaw.GetScaledAxis(EAxis::X)*In.Move.X+Yaw.GetScaledAxis(EAxis::Y)*In.Move.Y;const float WishL=Wish.Size();
	// melt
	const float MeltGoal=In.Puddle?1.f:0.f;Melt=FMath::FInterpConstantTo(Melt,MeltGoal,Dt,MeltGoal>0?1/.6f:1/.8f);if(In.Puddle!=bWasMelt){Emit(In.Puddle?FJellyEvent::Puddle:FJellyEvent::Reform,Com(),N,1);bWasMelt=In.Puddle;}
	const float M=MeltGoal>0?Melt:Melt*Melt*(3-2*Melt);
	const float Speed=V.Size();float Stick=FMath::Lerp(.22f,1.f,FMath::Clamp(1-Speed/250.f,0.f,1.f)),Wet=2.5f;if(WishL>.05f){Stick=.22f;Wet=1;}
	P.Rigid=0;P.Friction=1;P.Young=2600;P.Jiggle=6.6f;
	if(Essence==EEssence::Honey)Stick*=3;
	const bool Grip=In.Catch&&Melt<.2f;if(Grip){Stick=FMath::Max(Stick,WishL>.05f?.8f:1.7f);Wet=16;}
	if(!Grip&&Body.Touching>0&&N.Z<-.2f&&Essence!=EEssence::Honey){Stick=FMath::Min(Stick,.2f);Wet=0;} // undersides only hold while you hold on
	if(In.Clench){P.Young=9500;P.Jiggle=11;}
	// keep squeezing and the water comes out. What falls waters the ground and can be drunk again
	Wring=In.Clench&&bGrounded&&Speed<160&&Essence!=EEssence::Frost?Wring+Dt:0;
	if(Wring>.7f&&SizeGoal>.6f)
	{
		const float Was=SizeGoal,Rate=FMath::Min(.55f,.22f+.2f*(Wring-.7f))*FMath::Max(1.f,Size);SizeGoal=FMath::Max(.6f,SizeGoal-Rate*Dt);WringOut+=Was-SizeGoal;const float Each=.022f*FMath::Max(1.f,Size*.8f);
		if(auto*S=AStory::Get(GetWorld()))if(S->Dew&&WringOut>Each){WringOut-=Each;const float a=FMath::FRand()*UE_TWO_PI;const FVector o(FMath::Cos(a),FMath::Sin(a),0);S->Dew->Spill(Com()+o*46*Size,o*FMath::FRandRange(130.f,260.f)*FMath::Sqrt(Size)+FVector(0,0,FMath::FRandRange(60.f,190.f)),12*FMath::Pow(Each/.0105f,1/1.5f),1.6f);if(auto*G=AGoo::Get(GetWorld()))G->Burst(Com()+o*48*Size,o,160,3,.3f,1.2f,FVector::ZeroVector);UGSound(this,TEXT("peel"),Com(),.35f,1.35f);}
		if(auto*Wt=AWet::Get(GetWorld()))Wt->Add(Com()-N*46*Size,110*Size,Dt*1.6f);
	}
	if(Essence==EEssence::Frost){P.Rigid=.985f;Stick=0;Wet=0;P.Friction=.62f;}
	P.Young*=FMath::Pow(.004f,M);P.Tension=26*M;D.Roll=1-M;Stick*=1-M;P.Friction*=1-.93f*M;Wet*=1-M;P.Jiggle+=3*M;
	if(SinceJump<.15f&&!Grip){Stick=0;Wet=0;}
	{	// a body wedged between two walls waits to grow until it has room
		bTight=false;if(SizeGoal>Size+.01f){const FVector c=Com();const float r=50*Size*1.22f+4;FCollisionQueryParams Q(SCENE_QUERY_STAT(Tight),false,this);for(const FVector&a:{FVector(0,0,1),FVector(1,0,0),FVector(0,1,0),FVector(.7,.7,0),FVector(.7,-.7,0)}){FHitResult A,B;if(GetWorld()->LineTraceSingleByChannel(A,c,c+a*r,ECC_GameTraceChannel1,Q)&&GetWorld()->LineTraceSingleByChannel(B,c,c-a*r,ECC_GameTraceChannel1,Q)&&!(A.GetComponent()&&A.GetComponent()->IsSimulatingPhysics())&&!(B.GetComponent()&&B.GetComponent()->IsSimulatingPhysics())){bTight=true;break;}}}
	}
	P.Young*=1+1.5f*FMath::SmoothStep(.10f,.34f,AirTime); // off the ground the skin pulls it round again, so it rings instead of flying as an egg
	P.Young*=FMath::Max(.8f,Size); // a bigger body carries more of itself, so it is made of firmer jelly
	if(VaultT>0){Stick=0;Wet=0;}
	P.Stick=Stick;P.Wet=Wet;if(!bTight)Size=FMath::FInterpTo(Size,SizeGoal,Dt,FMath::Abs(SizeGoal-Size)>.25f?1.5f:3.f);if(FMath::Abs(P.Scale-Size)>.002f)P.Scale=Size;
	// drive
	FVector Acc=FVector::ZeroVector;D.Dir=V3();D.Up=G(N);
	if(bGrounded)
	{
		FVector T=Wish-N*FVector::DotProduct(Wish,N);const bool Wall=N.Z<.55f;const float Into=-FVector::DotProduct(Wish,N);
		if(Wall&&WishL>.05f&&N.Z>-.6f){FVector UpT=(FVector::UpVector-N*N.Z).GetSafeNormal();T=UpT*FMath::Max(Into,-.0f)+T;if(Into<-.35f)T-=UpT*.0f;}
		const float Max=(Wall?430.f:810.f)*(1-.72f*M)*FMath::Lerp(1.f,.55f,Grip?1.f:0.f)*FMath::Sqrt(Size);
		if(T.Size()>.05f){T=T.GetClampedToMaxSize(1);const FVector Dir=T.GetSafeNormal();D.Dir=G(T);D.Speed=Max;const float Along=FVector::DotProduct(V,Dir);Acc=Dir*FMath::Clamp((Max*T.Size()-Along)*8,-1000.f,1000.f);const FVector Side=V-Dir*Along-N*FVector::DotProduct(V,N);Acc-=(Side*(Essence==EEssence::Frost?5.f:3.2f)).GetClampedToMaxSize(Essence==EEssence::Frost?1100:700);
			if(Wall)Acc+=FVector(0,0,980)-N*620.f;}
		else {FVector Slide=V-N*FVector::DotProduct(V,N);Acc=-(Slide*(Essence==EEssence::Frost?4.5f:3.f)).GetClampedToMaxSize((Essence==EEssence::Frost?900.f:420.f)*(1-.9f*M));if(Grip&&Wall)Acc-=N*300;}
		if(In.Jump&&Melt<.3f&&Essence!=EEssence::Frost){JumpHold=FMath::Min(1.f,JumpHold+Dt/.35f);Acc-=N*1500*JumpHold;}
	}
	else if(WishL>.05f){Acc=Wish*1000*.18f*2.2f*FMath::Clamp(1.f-FVector::DotProduct(V,Wish.GetSafeNormal())/810.f,0.f,1.f);}
	if(!In.Jump&&!In.JumpUp)JumpHold=0;Charge=JumpHold;
	// a lip over the climb: when there is standing room above it, ooze out, up and over instead of being stopped by a hand's width of wood
	VaultT-=Dt;VaultLook-=Dt;if(bGrounded&&N.Z>.6f){ClimbT=0;ClimbZ=Com().Z;}else if(bGrounded&&N.Z<.4f&&WishL>.3f)ClimbT+=Dt;ClimbZ=FMath::Min(ClimbZ,(float)Com().Z);/* only a real climb earns it */
	if(VaultT<=0&&VaultLook<=0&&bGrounded&&ClimbT>.35f&&Com().Z-ClimbZ>130*Size&&N.Z<.55f&&WishL>.3f&&Essence!=EEssence::Frost&&M<.3f&&!In.JumpUp)
	{
		VaultLook=.12f;const FVector Nh=N.GetSafeNormal2D(),C0=Com();const float R=50*Size;
		if(!Nh.IsNearlyZero()&&FVector::DotProduct(Wish,-Nh)>.3f)
		{
			FCollisionQueryParams Q(SCENE_QUERY_STAT(Vault),false,this);const auto Sm=FCollisionShape::MakeSphere(R*.5f);auto Clear=[&](const FVector&A,const FVector&B){FHitResult H;return !GetWorld()->SweepSingleByChannel(H,A,B,FQuat::Identity,ECC_GameTraceChannel1,Sm,Q);};
			FHitResult L;const bool Lip=GetWorld()->SweepSingleByChannel(L,C0,C0+FVector(0,0,R*1.25f),FQuat::Identity,ECC_GameTraceChannel1,Sm,Q)&&!L.bStartPenetrating&&L.ImpactNormal.Z<-.35f&&L.GetComponent()&&!L.GetComponent()->IsSimulatingPhysics()&&!Cast<ACan>(L.GetActor())&&!Cast<ACritter>(L.GetActor());
			if(Lip)for(float o:{.6f,1.f,1.5f,2.1f,2.8f})
			{
				const FVector A=C0+Nh*(o*R);if(!Clear(C0+Nh*(R*.12f),A))break;bool Got=false;
				for(float h:{1.5f,2.2f,3.f,4.f})
				{
					const FVector B=A+FVector(0,0,h*R);if(!Clear(A,B))break;const FVector E=B-Nh*((o+.9f)*R);FHitResult F;if(!Clear(B,E)||!GetWorld()->SweepSingleByChannel(F,E,E-FVector(0,0,h*R),FQuat::Identity,ECC_GameTraceChannel1,Sm,Q)||F.ImpactNormal.Z<.7f)continue;
					VaultA=A;VaultB=B;VaultE=E;VaultN=0;VaultT=1.5f;Vaults++;Got=true;UE_LOG(LogUG,Display,TEXT("over the lip of %s at %s"),*GetNameSafe(L.GetActor()),*C0.ToCompactString());UGSound(this,"splat_soft",C0,.5f,1.3f);break;
				}
				if(Got)break;
			}
		}
	}
	if(VaultT>0)
	{
		const FVector Wp=VaultN==0?VaultA:VaultN==1?VaultB:VaultE,To=Wp-Com();if(To.Size()<34*Size+(VaultN==1?10:0)&&++VaultN>2)VaultT=0;
		if(WishL<.1f||In.Jump)VaultT=0;else{const FVector Want=To.GetSafeNormal()*(430.f*FMath::Sqrt(Size));Acc=((Want-V)*11).GetClampedToMaxSize(4200)+FVector(0,0,980);}
	}
	Body.ExtraAccel=G(Acc);
	if(In.JumpUp&&(bGrounded||Body.Anchored>0)&&SinceJump>.15f)
	{
		FVector J;if(In.Aim){const FVector L=LaunchVelocity();J=L-V*.85f;Emit(FJellyEvent::Launch,Com()-N*40,N,L.Size());}
		else{const float S=(700+110*JumpHold)*FMath::Sqrt(Size);const FVector Dir=(N+FVector(0,0,N.Z<-.3f?0.f:.75f)).GetSafeNormal();J=Dir*S;const float Vn=FVector::DotProduct(V,Dir);if(Vn<0)J-=Dir*Vn;if(N.Z<.4f)J+=Wish*180;Emit(FJellyEvent::Jump,Com()-N*40,N,S);}
		Kick(J);JumpHold=0;Coyote=0;bGrip=false;
	}
	if(Touch&&N.Z>.8f&&Speed<200){Quiet+=Dt;if(Quiet>.5f&&InHouse(Com()+FVector(0,0,20)))Safe=Com()+FVector(0,0,20);}else Quiet=0;
}
int32 AJelly::BodyId(UPrimitiveComponent*C){if(!C||(!C->IsSimulatingPhysics()&&C->Mobility!=EComponentMobility::Movable))return -1;if(int32*i=BodyIndex.Find(C))return*i;int32 i=Bodies.Add(C);BodyIndex.Add(C,i);return i;}
void AJelly::GatherContacts(float Dt)
{
	const int NS=Body.NS;SurfN.assign(NS,V3());for(int f=0;f<Body.NF;f++){const int*a=&Body.Face[f*3];V3 q=Gel::Cross(Body.X[a[1]]-Body.X[a[0]],Body.X[a[2]]-Body.X[a[0]]);for(int k=0;k<3;k++)SurfN[a[k]]+=q;}
	struct FRaw{UPrimitiveComponent*C=nullptr;FVector P,N;float Mu=1,St=1;bool Ok=false;};static TArray<FRaw> Raw;Raw.SetNum(NS);
	UWorld*W=GetWorld();FCollisionQueryParams Q(SCENE_QUERY_STAT(Gel),false,this);Q.bReturnPhysicalMaterial=false;const float R=Body.P.Radius*Body.P.Scale;const float Reach=FMath::Max(14.f,R*.30f);const FVector C0=Com();const ECollisionChannel Ch=ECC_GameTraceChannel1;const float SR=1.5f*FMath::Max(1.f,Size);const FCollisionShape Sh=FCollisionShape::MakeSphere(SR);
	ParallelFor(NS,[&](int32 i){
		FRaw&O=Raw[i];O=FRaw();const FVector X=F(Body.X[i]),V=F(Body.V[i]);const FVector Pred=X+V*Dt;const Gel::Contact&Old=Body.Contacts[i];float Best=1e9f;
		auto Take=[&](const FHitResult&H){const FVector n=H.bStartPenetrating?H.Normal:H.ImpactNormal;const float d=FVector::DotProduct(Pred-H.ImpactPoint,n);if(d<Best){Best=d;O.Ok=true;O.C=H.GetComponent();O.P=H.ImpactPoint;O.N=n;}};
		const FVector n=F(Gel::Norm(SurfN[i]));const FVector ToC=C0-X;const float In_=FMath::Min(R*.25f,(float)ToC.Size()*.45f);const FVector Inner=X-n*In_;
		FHitResult H;bool Hit=W->SweepSingleByChannel(H,Inner,Pred+n*Reach,FQuat::Identity,Ch,Sh,Q);
		if(Hit&&H.bStartPenetrating){Hit=W->SweepSingleByChannel(H,X+ToC*.6f,Pred+n*Reach,FQuat::Identity,Ch,Sh,Q);if(Hit&&H.bStartPenetrating)Hit=false;}
		if(Hit&&FVector::DotProduct(H.ImpactNormal,H.TraceEnd-H.TraceStart)<0)Take(H);
		if(Old.Valid){const FVector on=F(Old.N);FHitResult K;if(W->SweepSingleByChannel(K,X+on*10.f,X-on*Reach,FQuat::Identity,Ch,Sh,Q)&&!K.bStartPenetrating)Take(K);}
	},NS<64);
	float Slip=0;if(auto*Wt=AWet::Get(GetWorld()))Slip=FMath::SmoothStep(.18f,.7f,Wt->At(Com()-Up()*42*Size));
	for(int i=0;i<NS;i++){Gel::Contact&c=Body.Contacts[i];const FRaw&r=Raw[i];c.Valid=r.Ok;if(!r.Ok)continue;c.P=G(r.P);c.N=G(r.N.GetSafeNormal());c.Body=BodyId(r.C);c.Vel=V3();c.Mu=1-.62f*Slip;c.Stick=1-.5f*Slip;
		if(r.C){if(c.Body>=0){auto*Y=Cast<AYield>(r.C->GetOwner());c.Vel=G(Y&&!r.C->IsSimulatingPhysics()?Y->SurfaceVelocity(r.P):r.C->GetPhysicsLinearVelocityAtPoint(r.P));}if(r.C->ComponentTags.Num()){if(r.C->ComponentHasTag("Slick")){c.Mu=.12f;c.Stick=.05f;}else if(r.C->ComponentHasTag("Glass")){c.Mu=.5f;c.Stick=.7f;}}}}
}
void AJelly::PushWorld()
{
	struct S{FVector I=FVector::ZeroVector,P=FVector::ZeroVector;float W=0;};TMap<int32,S> Sum;
	for(int i=0;i<Body.NS;i++){const auto&c=Body.Contacts[i];int b=c.Valid?c.Body:Body.Anchors[i].On?Body.Anchors[i].Body:-1;if(b<0)continue;const FVector I=F(Body.Reaction[i]);const float w=I.Size();if(w<1e-4f)continue;S&s=Sum.FindOrAdd(b);s.I+=I;s.P+=F(Body.X[i])*w;s.W+=w;}
	for(auto&k:Sum){UPrimitiveComponent*C=Bodies[k.Key].Get();if(!C)continue;const FVector At=k.Value.P/k.Value.W;if(auto*Y=Cast<AYield>(C->GetOwner())){const float hit=FMath::Abs((float)FVector::DotProduct(PrevVel,k.Value.I.GetSafeNormal()));float&Pk=HitPeak.FindOrAdd(k.Key);const bool Fresh=!TouchedNow.Contains(k.Key)&&!TouchedBefore.Contains(k.Key);if(Fresh)Pk=0;if(Fresh||hit>Pk*1.25f+120)Pk=hit,Y->Struck(At,PrevVel,FMath::Max(hit,k.Value.I.Size()/25.f*.5f),Essence==EEssence::Frost);TouchedNow.Add(k.Key);if(!C->IsSimulatingPhysics()){Y->Load(At,k.Value.I,LastDt);continue;}}if(!C->IsSimulatingPhysics())continue;const float Max=C->GetMass()*FMath::Max(260.f,(float)Vel().Size()*1.1f);C->AddImpulseAtLocation(k.Value.I.GetClampedToMaxSize(Max),k.Value.P/k.Value.W);}
}
void AJelly::Tick(float Dt)
{
	Super::Tick(Dt);if(Body.NV==0)return;Events.Reset();ReadInput();Verbs(Dt);
	const double t0=FPlatformTime::Seconds();double tc=0;/* a late frame must not make the next one later: no more catching up than a thirtieth of a second, and a second pass only for a body at speed */const float Use=FMath::Min(Dt,1/29.f);const FVector V0=Vel();const int Steps=Use>1/40.f&&V0.Size()>900?2:1;LastDt=Use/Steps;TouchedBefore=TouchedNow;TouchedNow.Reset();const int Was=Body.Touching;const bool WasAnch=Body.Anchored>12;
	for(int s=0;s<Steps;s++){const float d=Use/Steps;const double a=FPlatformTime::Seconds();GatherContacts(d);tc+=FPlatformTime::Seconds()-a;Body.P.Substeps=FMath::Clamp(FMath::CeilToInt(d*600-.05f),2,Steps>1?8:14);Body.Step(d);Contain();
		// a broken solve goes back to the last good place before it can push anything else
		if(!FMath::IsFinite(Body.Com.x+Body.Com.y+Body.Com.z+Body.Vel.x+Body.Vel.y+Body.Vel.z)){UE_LOG(LogUG,Error,TEXT("jelly went non-finite"));Place(Safe);break;}
		PushWorld();}
	ContactMs=tc*1000;SolveMs=(FPlatformTime::Seconds()-t0-tc)*1000;
	const FVector N=Up();if(Body.Touching>0&&Was==0){const float Hit=-FVector::DotProduct(V0,N);if(Hit>90)Emit(FJellyEvent::Splat,Com()-N*35*Size,N,Hit);}
	if(In.Catch&&Body.Anchored>12&&!bGrip){bGrip=true;Emit(FJellyEvent::Grab,Com()-N*35,N,1);}if(!In.Catch)bGrip=false;if(WasAnch&&Body.Touching==0)Emit(FJellyEvent::Peel,Com()-N*45,N,(float)Vel().Size());
	SetActorLocation(Com());
	// fallen far, or out of the house for two seconds: back to the last good place (the ending flies out on purpose, with input locked)
	OutFor=!bInputLocked&&!InHouse(Com())?OutFor+Use:0;if(Com().Z<-4200||OutFor>2){GRescues++;UE_LOG(LogUG,Display,TEXT("jelly rescued from %s"),*Com().ToCompactString());Place(Safe);OutFor=0;}
	Face(Dt);const double t1=FPlatformTime::Seconds();Render(Dt);SkinMs=(FPlatformTime::Seconds()-t1)*1000;DrawArc();
}
void AJelly::Face(float Dt)
{
	const FVector V=Vel();const FVector V2(V.X,V.Y,0);const float Sp=V2.Size();Idle=(Sp<25&&In.Move.IsNearlyZero())?Idle+Dt:0;
	if(In.Aim)FaceWant=View.X;else if(Sp>40)FaceWant=V2.Rotation().Yaw;else if(!In.Move.IsNearlyZero())FaceWant=View.X+FMath::RadiansToDegrees(FMath::Atan2(In.Move.Y,In.Move.X));else if(Idle>1.6f)FaceWant=(CamPos-Com()).Rotation().Yaw;
	const float d=FMath::FindDeltaAngleDegrees(FaceYaw,FaceWant);FaceYaw+=d*(1-FMath::Exp(-6*Dt));
	FVector Fd=FRotator(0,FaceYaw,0).Vector();const FVector N=Up();if(Body.Touching>0){const float a=FVector::DotProduct(Fd,N);if(a<0)Fd=(Fd-N*a*1.6f).GetSafeNormal();}
	const float PitchUp=FMath::Lerp(20.f,58.f,Melt)+FMath::Clamp((float)V.Z*.018f,-14.f,16.f);const float Sep=FMath::Lerp(21.f,24.f,Melt);FQuat Q=Fd.ToOrientationQuat();
	const float r=EyeR*FMath::Pow(Size,.8f);for(int e=0;e<2;e++){const FVector dir=Q.RotateVector(FRotator(PitchUp,e?Sep:-Sep,0).Vector());float Far=6;for(int i=0;i<Body.NS;i++){const FVector p=F(Body.X[i]-Body.Com);const float a=FVector::DotProduct(p,dir);if(a>0&&a>p.Size()*.93f)Far=FMath::Max(Far,a);}EyeDist[e]=FMath::FInterpTo(EyeDist[e],Far,Dt,22);EyeP[e]=dir*(EyeDist[e]-r*.52f);if(Melt>.01f){const FVector Rt=Q.GetRightVector();const FVector Xy=Fd*10.f+Rt*(e?r*1.22f:-r*1.22f);float Top=-1e9;for(int i=0;i<Body.NS;i++){const FVector p=F(Body.X[i]-Body.Com);const float d2=(p.X-Xy.X)*(p.X-Xy.X)+(p.Y-Xy.Y)*(p.Y-Xy.Y);if(d2<18*18)Top=FMath::Max(Top,(float)p.Z);}if(Top>-1e8)EyeP[e]=FMath::Lerp(EyeP[e],FVector(Xy.X,Xy.Y,Top-r*.30f),FMath::SmoothStep(.15f,.8f,Melt));}}
	FVector Look=Q.GetForwardVector();if(LookAtWeight>.01f)Look=FMath::Lerp(Look,(LookAt-Com()).GetSafeNormal(),LookAtWeight);else if(Idle>1.6f)Look=(CamPos-Com()).GetSafeNormal();else Look=(Look*600+V*.5f).GetSafeNormal();{const FVector TC=(CamPos-Com()).GetSafeNormal();const float See=FMath::Clamp(FVector::DotProduct((EyeP[0]+EyeP[1]).GetSafeNormal(),TC)*1.6f+.25f,0.f,1.f);if(LookAtWeight<.3f)Look=(Look+TC*.62f*See).GetSafeNormal();}EyeD=FMath::VInterpTo(EyeD,Look,Dt,11).GetSafeNormal();
	BlinkT-=Dt;if(BlinkT<0)BlinkT=FMath::FRandRange(1.8f,5.f);const float b=FMath::Max(0.f,1-FMath::Abs(BlinkT-.09f)/.09f);const float dv=(V-PrevVel).Size();PrevVel=V;Wobble=FMath::Max(Wobble-Dt*3.f,FMath::Clamp((dv-160)/500.f,0.f,1.f));Blink=FMath::Clamp(FMath::Max3(b,Wobble*.75f,In.Clench?.62f:0.f)+Charge*.25f,0.f,1.f);
}
void AJelly::UpdateField()
{
	// built on a worker while the rest of the world ticks, collected in FinishField before the frame is drawn, so mesh and field always match
	if(bField)FinishField();FieldP=SkP;for(auto&p:FieldP)p-=Body.Com;FieldNm=SkN;FieldJob=UE::Tasks::Launch(UE_SOURCE_LOCATION,[this]{Field.Build(FieldP,FieldNm);const int n=Field.D.size();FieldH.SetNumUninitialized(n);for(int i=0;i<n;i++)FieldH[i]=FFloat16(Field.D[i]);},UE::Tasks::ETaskPriority::High);bField=true;
}
void AJelly::FinishField()
{
	if(!bField)return;bField=false;const double t0=FPlatformTime::Seconds();FieldJob.Wait();SkinMs+=(FPlatformTime::Seconds()-t0)*1000;if(!FieldTex||!FieldTex->GetResource())return;
	if(Mat)Mat->SetVectorParameterValue("FieldMin",FLinearColor(Field.Min.x,Field.Min.y,Field.Min.z,0));if(Mat)Mat->SetVectorParameterValue("FieldCell",FLinearColor(Field.Cell.x,Field.Cell.y,Field.Cell.z,0));
	TArray<FFloat16> H=MoveTemp(FieldH);
	FTextureResource*R=FieldTex->GetResource();const int N=Field.N;ENQUEUE_RENDER_COMMAND(GelField)([R,N,H=MoveTemp(H)](FRHICommandListImmediate&L2){if(FRHITexture*T=R->TextureRHI){FUpdateTextureRegion3D Rg(0,0,0,0,0,0,N,N,N);L2.UpdateTexture3D(T,0,Rg,N*2,N*N*2,(const uint8*)H.GetData());}});
}
void AJelly::Render(float Dt)
{
	Body.Skin(SkP,SkN);const V3 C=Body.Com;const int n=Body.NK;const float r=EyeR*FMath::Pow(Size,.8f);
	// round body: the skin bulges radially over each eye. Melted flat, a radial push would tear the thin sheet into spikes, so the top sheet is only ever lifted, never spread
	const float Fl=FMath::SmoothStep(.12f,.45f,Melt);
	if(Fl>0)for(int e=0;e<2;e++){const V3 q=C+G(EyeP[e]);const float R0=r+1.3f;for(int i=0;i<n;i++){if(SkN[i].z<.15f)continue;V3&p=SkP[i];const float h=FMath::Sqrt(FMath::Square(p.x-q.x)+FMath::Square(p.y-q.y));if(h>R0*2)continue;const float top=h<R0?q.z+FMath::Sqrt(R0*R0-h*h):-1e9f,sk=q.z+R0*FMath::Exp(-FMath::Square(h/(R0*.95f)))-R0*.12f;const float z=FMath::Max3((float)p.z,top,FMath::Min(sk,(float)p.z+R0*1.6f));p.z=FMath::Lerp((float)p.z,z,Fl*(1-FMath::SmoothStep(R0*1.4f,R0*2,h)));}}
	if(Fl<1)for(int e=0;e<2;e++){const V3 q=C+G(EyeP[e]);const float rm=r+1.1f;for(auto&p:SkP){V3 d=p-q;const float l2=Gel::Dot(d,d);if(l2>rm*rm*4||l2<1)continue;const float l=std::sqrt(l2);const float g=.5f*(l+rm+std::sqrt((l-rm)*(l-rm)+9.f));const float w=(1-Fl)*(1-FMath::SmoothStep(rm*1.25f,rm*2.f,l));p=q+d*(FMath::Lerp(l,g,w)/l);}}
	std::fill(SkN.begin(),SkN.end(),V3());for(int t=0;t<Body.NKT;t++){const int*f=&Body.SkinTri[t*3];V3 q=Gel::Cross(SkP[f[1]]-SkP[f[0]],SkP[f[2]]-SkP[f[0]]);SkN[f[0]]+=q;SkN[f[1]]+=q;SkN[f[2]]+=q;}
	for(int i=0;i<n;i++){SkN[i]=Gel::Norm(SkN[i]);MP[i]=F(SkP[i]-C);MN[i]=F(SkN[i]);}
	Skin->SetWorldLocationAndRotation(F(C),FQuat::Identity);Shade->SetWorldLocationAndRotation(F(C),FQuat::Identity);
	Skin->UpdateMeshSection_LinearColor(0,MP,MN,UV,Col,Tan);Shade->UpdateMeshSection_LinearColor(0,MP,MN,UV,Col,Tan);
	UpdateField();
	TArray<FLinearColor> D;D.SetNumZeroed(DataW);for(int i=0;i<Bubs.Num();i++){const FBub&b=Bubs[i];V3 p;for(int k=0;k<4;k++)p+=Body.X[Body.Tet[b.T*4+k]]*b.B[k];p-=C;D[i]=FLinearColor(p.x,p.y,p.z,b.R*Size);}
	for(int e=0;e<2;e++){D[48+e*2]=FLinearColor(EyeP[e].X,EyeP[e].Y,EyeP[e].Z,r);/* an eye cannot turn further than its socket */FVector Lk=EyeD;const FVector So=EyeP[e].GetSafeNormal();const float ct=FVector::DotProduct(Lk,So);if(ct<.76f){const FVector pr=(Lk-So*ct).GetSafeNormal();Lk=So*.76f+pr*.65f;}D[49+e*2]=FLinearColor(Lk.X,Lk.Y,Lk.Z,Blink);}D[52]=FLinearColor(C.x,C.y,C.z,Size);{const Gel::V3 nf=Body.SupportN;float lo=1e9f;if(Body.Touching>8){for(int i=0;i<Body.NS;i++)lo=FMath::Min(lo,Gel::Dot(Body.X[i]-C,nf));D[56]=FLinearColor(nf.x,nf.y,nf.z,lo);}else D[56]=FLinearColor(0,0,0,0);}if(auto*Hl=AHold::Get(GetWorld()))for(int h=0;h<FMath::Min(3,Hl->Items.Num());h++){auto*Hc=Hl->Items[h].C.Get();if(!Hc)continue;const FVector q=Hc->Bounds.Origin-F(C);D[53+h]=FLinearColor(q.X,q.Y,q.Z,FMath::Min(Hc->Bounds.SphereRadius,(double)Hl->Items[h].R*1.75));}
	if(DataTex&&DataTex->GetResource()){FTextureResource*R=DataTex->GetResource();ENQUEUE_RENDER_COMMAND(GelData)([R,D=MoveTemp(D)](FRHICommandListImmediate&L){if(FRHITexture*T=R->TextureRHI)L.UpdateTexture2D(T,0,FUpdateTextureRegion2D(0,0,0,0,DataW,1),DataW*16,(const uint8*)D.GetData());});}
	SunSample();if(Mat){Mat->SetVectorParameterValue("Center",FLinearColor(C.x,C.y,C.z,Size));FLinearColor Tint(.0,.0,.0,0);if(Essence==EEssence::Honey)Tint=FLinearColor(1,0,0,1);else if(Essence==EEssence::Frost)Tint=FLinearColor(0,1,0,1);else if(Essence==EEssence::Glow)Tint=FLinearColor(0,0,1,1);Mat->SetVectorParameterValue("Essence",Tint);}
}
void AJelly::SunSample()
{
	if(!Sun.IsValid()||!Mat)return;const FVector S=-Sun->GetActorForwardVector();FCollisionQueryParams Q(SCENE_QUERY_STAT(GelSun),false,this);int Open=0;const FVector C=Com();const FVector A=FVector::CrossProduct(S,FVector::UpVector).GetSafeNormal(),B=FVector::CrossProduct(S,A);const float o=26*Size;
	for(int i=0;i<5;i++){const FVector P=C+(i==1?A:i==2?-A:i==3?B:i==4?-B:FVector::ZeroVector)*o;FHitResult H;if(!GetWorld()->LineTraceSingleByChannel(H,P+S*10,P+S*9000,ECC_Visibility,Q))Open++;}
	SunVis=FMath::FInterpTo(SunVis,Open/5.f,GetWorld()->GetDeltaSeconds(),14);const auto*L=Cast<UDirectionalLightComponent>(Sun->GetLightComponent());const FLinearColor I=L->GetLightColor()*(L->bUseTemperature?FLinearColor::MakeFromColorTemperature(L->Temperature):FLinearColor::White)*L->Intensity;
	Mat->SetVectorParameterValue("SunDir",FLinearColor(S.X,S.Y,S.Z,0));Mat->SetVectorParameterValue("SunColor",I*SunVis);
	if(!Mpc)Mpc=LoadObject<UMaterialParameterCollection>(nullptr,TEXT("/Game/Mat/MPC_World.MPC_World"));if(Mpc)if(auto*Pc=GetWorld()->GetParameterCollectionInstance(Mpc)){Pc->SetVectorParameterValue("Sun",FLinearColor(S.X,S.Y,S.Z,0));Pc->SetVectorParameterValue("SunCol",I*FMath::Lerp(.12f,1.f,SunVis));}
	{const FVector U=Body.Touching>0?Up():FVector::UpVector;const float Rw=50*Size*(1+.7f*FMath::Clamp(Melt,0.f,1.f));Contact->SetWorldLocationAndRotation(C-U*60*Size,(-U).Rotation());Contact->SetWorldScale3D(FVector(Size));if(ContactMat){ContactMat->SetVectorParameterValue("Center",FLinearColor(C.X,C.Y,C.Z,Rw));ContactMat->SetVectorParameterValue("Up",FLinearColor(U.X,U.Y,U.Z,0));}}
	Caustic->SetWorldLocationAndRotation(C-S*130*Size,(-S).Rotation());Caustic->SetVisibility(SunVis>.02f);if(CausticMat){CausticMat->SetVectorParameterValue("Center",FLinearColor(C.X,C.Y,C.Z,50*Size));CausticMat->SetVectorParameterValue("SunDir",FLinearColor(S.X,S.Y,S.Z,0));CausticMat->SetVectorParameterValue("SunColor",I*SunVis);CausticMat->SetScalarParameterValue("Flat",FMath::Clamp(Melt,0.f,1.f));}
}
void AJelly::DrawArc()
{
	auto*Hl=AHold::Get(GetWorld());UStaticMeshComponent*Shot=Hl?Hl->Last():nullptr;const bool Show=In.Aim&&(Shot||bGrounded||Body.Anchored>0);Arc->SetVisibility(Show);if(!Show){if(Arc->GetInstanceCount())Arc->ClearInstances();return;}
	TArray<FTransform> T;FVector P=Com(),V=LaunchVelocity();FCollisionQueryParams Q(SCENE_QUERY_STAT(Arc),false,this);float acc=0;for(int i=0;i<150;i++){const FVector Nx=P+V*(1/60.f);V.Z-=980/60.f;V*=1-.05f/60.f;FHitResult H;if(GetWorld()->LineTraceSingleByChannel(H,P,Nx,ECC_GameTraceChannel1,Q)){T.Add(FTransform(FRotationMatrix::MakeFromZ(H.ImpactNormal).ToQuat(),H.ImpactPoint,FVector(.42,.42,.02)));break;}acc+=(Nx-P).Size();P=Nx;if(acc>46&&i>5){acc=0;T.Add(FTransform(FQuat::Identity,P,FVector(FMath::Lerp(.085f,.04f,i/150.f))));}}
	if(!bGrounded&&Body.Anchored==0)T.Reset();
	// what the held thing would do: smaller, closer dots
	if(Shot){P=Com();V=Hl->FireVelocity(this)+Vel()*.5f;Q.AddIgnoredActor(Shot->GetOwner());acc=0;for(int i=0;i<110;i++){const FVector Nx=P+V*(1/60.f);V.Z-=980/60.f;FHitResult H;if(GetWorld()->LineTraceSingleByChannel(H,P,Nx,ECC_Visibility,Q)){T.Add(FTransform(FRotationMatrix::MakeFromZ(H.ImpactNormal).ToQuat(),H.ImpactPoint,FVector(.2,.2,.015)));break;}acc+=(Nx-P).Size();P=Nx;if(acc>24&&i>4){acc=0;T.Add(FTransform(FQuat::Identity,P,FVector(.034f)));}}}
	Arc->ClearInstances();Arc->AddInstances(T,false,true);
}
// things you could pick up and look behind never push the lens: they open up instead
static bool Alive(const UPrimitiveComponent*C){const AActor*O=C?C->GetOwner():nullptr;return O&&(O->IsA<ACritter>()||O->IsA<AFoeCentipede>()||O->IsA<AFriendBee>()||O->IsA<AFriendAnts>());}
static bool SoftBlock(const UPrimitiveComponent*C)
{
	if(Alive(C))return false; // nobody living is ever cut open: the lens goes round them
	const auto*M=Cast<UStaticMeshComponent>(C);if(!M||M->IsA<UInstancedStaticMeshComponent>())return false;const FVector E=M->Bounds.BoxExtent;if(Cast<AUGProp>(M->GetOwner()))return M->Bounds.SphereRadius<950;if(M->Bounds.SphereRadius>720)return false;return E.Z*2.6f>FMath::Min(E.X,E.Y);
}
bool AJelly::CamSweep(FHitResult&H,const FVector&A,const FVector&B,float R)
{
	FCollisionQueryParams Q(SCENE_QUERY_STAT(GelCam),false,this);for(int i=0;i<12;i++){if(!GetWorld()->SweepSingleByChannel(H,A,B,FQuat::Identity,ECC_Camera,FCollisionShape::MakeSphere(R),Q))return false;if(!SoftBlock(H.GetComponent()))return true;Q.AddIgnoredComponent(H.GetComponent());}return true;
}
void AJelly::Cutaway(float Dt)
{
	if(!CutMat){CutMat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Mat/M_SurfaceCut.M_SurfaceCut"));SurfMat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Mat/M_Surface.M_Surface"));}if(!CutMat||!SurfMat)return;
	const FVector A=CamPos,B=Com();const float L=FVector::Dist(A,B);for(auto&c:Cuts)c.Left-=Dt;
	if(!bFree&&L>80){TArray<FOverlapResult> O;FCollisionQueryParams Q(SCENE_QUERY_STAT(GelCut),false,this);FCollisionObjectQueryParams Ob;Ob.AddObjectTypesToQuery(ECC_WorldStatic);Ob.AddObjectTypesToQuery(ECC_WorldDynamic);Ob.AddObjectTypesToQuery(ECC_PhysicsBody);const float R=62*Size;
		GetWorld()->OverlapMultiByObjectType(O,(A+B)*.5f,FRotationMatrix::MakeFromZ((B-A)/L).ToQuat(),Ob,FCollisionShape::MakeCapsule(R,L*.5f),Q);
		for(auto&o:O){auto*C=Cast<UStaticMeshComponent>(o.GetComponent());if(!C||Alive(C)||!(SoftBlock(C)||(bLens&&C->Bounds.SphereRadius<9000)))continue;/* only what truly hides Pip opens up; the floor underneath never does */{bool Hides=false;const FVector Rt=FVector::CrossProduct((B-A)/L,FVector::UpVector).GetSafeNormal(),Uv=FVector::CrossProduct(Rt,(B-A)/L);const float Rb=36*Size;const FVector Pts[]={B,B+Uv*Rb,B+Rt*Rb,B-Rt*Rb,B-Uv*Rb*.45f};FCollisionQueryParams Qc(SCENE_QUERY_STAT(GelHide),true,this);for(auto&p:Pts){FHitResult Hc;if(C->LineTraceComponent(Hc,A,p,Qc)||C->LineTraceComponent(Hc,p,A,Qc)){Hides=true;break;}}if(!Hides){FVector Cp;const float Cd=C->GetClosestPointOnCollision(A,Cp);Hides=Cd>=0&&Cd<48;} /* the lens is in it or against it */if(!Hides)continue;}if(auto*F0=Cuts.FindByPredicate([&](const FCut&c){return c.C.Get()==C;})){F0->Left=.5f;continue;}if(Cuts.Num()>24)break;
			FCut K;K.C=C;K.Left=.5f;bool Any=false;for(int m=0;m<C->GetNumMaterials();m++){UMaterialInterface*Mi=C->GetMaterial(m);if(!Mi||Mi->GetBaseMaterial()!=SurfMat){K.Was.Add(nullptr);K.Now.Add(nullptr);continue;}TObjectPtr<UMaterialInstanceDynamic>&V=CutOf.FindOrAdd(Mi);if(!V){V=UMaterialInstanceDynamic::Create(CutMat,this);if(auto*In0=Cast<UMaterialInstance>(Mi))V->CopyMaterialUniformParameters(In0);}K.Was.Add(Mi);K.Now.Add(V);C->SetMaterial(m,V);Any=true;}if(Any)Cuts.Add(K);}}
	for(int i=Cuts.Num()-1;i>=0;i--)if(Cuts[i].Left<=0||!Cuts[i].C.IsValid()){if(auto*C=Cuts[i].C.Get())for(int m=0;m<Cuts[i].Was.Num();m++)if(Cuts[i].Was[m].IsValid()&&C->GetMaterial(m)==Cuts[i].Now[m].Get())C->SetMaterial(m,Cuts[i].Was[m].Get());Cuts.RemoveAtSwap(i);}
}
void AJelly::CalcCamera(float Dt,FMinimalViewInfo&Out)
{
	const FVector Tgt=Com()+FVector(0,0,34*Size);if(!bCamInit){CamTarget=Tgt;CamDist=Zoom;bCamInit=true;}
	const FVector Err=Tgt-CamTarget;CamTarget+=FVector(Err.X*(1-FMath::Exp(-14*Dt)),Err.Y*(1-FMath::Exp(-14*Dt)),Err.Z*(1-FMath::Exp(-7*Dt)));
	const float Sp=Vel().Size();const float Want=Zoom*FMath::Pow(Size,.82f)*(1+FMath::Clamp(Sp/810.f-.4f,0.f,1.2f)*.14f)*(In.Aim?.82f:1);const FVector Dir=-FRotator(View.Y,View.X,0).Vector();
	FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(GelCam),false,this);
	// the followed point trails the jelly; it must never be left on the far side of a board
	if(CamSweep(H,Com(),CamTarget,20))CamTarget=H.bStartPenetrating?Com():H.Location;
	// squashed flat or tucked in a corner, the point it looks at can start inside something: look from just above it then
	auto Room=[&](const FVector&Dr){FHitResult h;if(!CamSweep(h,CamTarget,CamTarget+Dr*Want,20))return Want;if(!h.bStartPenetrating)return (float)h.Distance-4;const FVector Up=CamTarget+FVector(0,0,30);if(!CamSweep(h,Up,Up+Dr*Want,6))return Want;return h.bStartPenetrating?Want*.6f:(float)h.Distance-4;};
	float D=Room(Dir);
	// boxed in: look for a better seat round the jelly (a little higher, a little to the side) rather than pushing the lens into it
	float WY=0,WP=0;if(D<Want*.55f){static const float Ys[]={0,24,-24,50,-50,82,-82,120,-120};static const float Ps[]={0,-14,-28,-44,-58};float Best=-1e9;for(float y:Ys)for(float p:Ps){const float Pt=FMath::Clamp((float)View.Y+p,-72.f,40.f);const FVector Dr=-FRotator(Pt,View.X+y,0).Vector();const float d=Room(Dr);const float Sc=FMath::Min(d,Want*.9f)-FMath::Abs(y)*1.3f*Size-FMath::Abs(p)*1.5f*Size-(FMath::Abs(y-CamYaw)+FMath::Abs(Pt-View.Y-CamLift))*.5f*Size;if(Sc>Best){Best=Sc;WY=y;WP=Pt-View.Y;}}}
	const bool Seek=WY!=0||WP!=0;{	// the seat is chosen, then drifted to: eased both in and out, and a fresh choice has to last a moment before it counts
		SeatT=(FMath::Abs(WY-SeatY)+FMath::Abs(WP-SeatP)>9)?SeatT+Dt:0;if(SeatT>(Seek?.10f:.45f)){SeatY=WY;SeatP=WP;SeatT=0;}const float W2=Seek?5.2f:2.6f;CamYawV+=((SeatY-CamYaw)*W2*W2-2*W2*CamYawV)*FMath::Min(Dt,.033f);CamLiftV+=((SeatP-CamLift)*W2*W2-2*W2*CamLiftV)*FMath::Min(Dt,.033f);CamYaw+=CamYawV*FMath::Min(Dt,.033f);CamLift+=CamLiftV*FMath::Min(Dt,.033f);}
	const float VP=View.Y+CamLift,VY=View.X+CamYaw;const FVector Dir2=-FRotator(VP,VY,0).Vector();
	if(FMath::Abs(CamYaw)+FMath::Abs(CamLift)>.3f)D=Room(Dir2);
	// never so close that Pip fills the picture: past this point the lens stays put and whatever is in the way opens up, walls and all
	const float Mn=FMath::Min(Want,250.f*FMath::Pow(Size,.9f));bLens=D<Mn+2;D=FMath::Max(D,Mn);
	// something flicking past for a moment is not worth a lurch
	BlockT=D<CamDist-30?BlockT+Dt:0;if(D<CamDist){if(BlockT>.10f||D>CamDist-30)CamDist=FMath::FInterpTo(CamDist,D,Dt,7.f);}else CamDist=FMath::FInterpTo(CamDist,D,Dt,2.2f);CamPos=CamTarget+Dir2*CamDist;
	{	// a creature walking into the lens pushes it gently up and back instead of swallowing it
		FVector Push(0);TArray<FOverlapResult> O;FCollisionObjectQueryParams Ob;Ob.AddObjectTypesToQuery(ECC_WorldDynamic);Ob.AddObjectTypesToQuery(ECC_PhysicsBody);Ob.AddObjectTypesToQuery(ECC_WorldStatic);GetWorld()->OverlapMultiByObjectType(O,CamPos,FQuat::Identity,Ob,FCollisionShape::MakeSphere(70),Q);
		for(auto&o:O)if(Alive(o.GetComponent())){const FBoxSphereBounds Bb=o.GetComponent()->Bounds;Push=FVector(0,0,FMath::Clamp((float)(Bb.Origin.Z+Bb.BoxExtent.Z+90-CamPos.Z),0.f,900.f));}
		CamPush=FMath::VInterpTo(CamPush,Push,Dt,Push.IsNearlyZero()?1.6f:6.f);if(CamPush.Size()>2){FHitResult Hp;if(CamSweep(Hp,CamPos,CamPos+CamPush,14))CamPush*=Hp.Time*.9f;CamPos+=CamPush;}
	}
	Cutaway(Dt);CamFrames++;{const float cd=FVector::Dist(CamPos,Com());FHitResult Hb;if(cd<105*Size||CamSweep(Hb,CamPos,Com()+(CamPos-Com()).GetSafeNormal()*30*Size,2))CamBlind++;}if(GetWorld()->OverlapBlockingTestByChannel(CamPos,FQuat::Identity,ECC_Camera,FCollisionShape::MakeSphere(6),Q))CamBuried++;
	{const FRotator Rl(VP,VY,0);const float pw=FMath::Clamp((float)CamPush.Size()/160.f,0.f,1.f);Cam->SetWorldLocationAndRotation(CamPos,pw>.01f?FQuat::Slerp(Rl.Quaternion(),(CamTarget-CamPos).ToOrientationQuat(),pw):Rl.Quaternion());}const float Fov=56+FMath::Clamp((Sp-500)/900.f,0.f,1.f)*9-(In.Aim?4:0);Cam->SetFieldOfView(FMath::FInterpTo(Cam->FieldOfView,Fov,Dt,4));
	Cam->GetCameraView(Dt,Out);auto&S=Out.PostProcessSettings;Out.PostProcessBlendWeight=1;S.bOverride_DepthOfFieldFocalDistance=S.bOverride_DepthOfFieldFstop=S.bOverride_DepthOfFieldSensorWidth=true;{	// a macro lens that behaves like one operator's hand: focus racks to Pip's eyes, and the aperture closes as Pip grows, as the lens gets close, and while aiming, so Pip is always whole and sharp and the world reads at the right size
		const float Fd=FMath::Max(40.f,(float)FVector::Dist(CamPos,Com())-Size*24);FocusD=FocusD<=0||FMath::Abs(Fd-FocusD)>1500?Fd:FMath::FInterpTo(FocusD,Fd,Dt,9.f);const float Close=FMath::Clamp(520*FMath::Pow(Size,.82f)/FMath::Max(60.f,FocusD),.7f,2.8f);
		const float Fs=FMath::Clamp(1.7f*FMath::Pow(FMath::Max(.5f,Size),.95f)*FMath::Pow(Close,1.25f)*(In.Aim?2.3f:1.f)*(1+.35f*FMath::Clamp(Sp/1200.f,0.f,1.f)),1.4f,14.f);FStop=FStop<=0?Fs:FMath::Exp(FMath::FInterpTo(FMath::Loge(FStop),FMath::Loge(Fs),Dt,2.6f));
		// stop and look round, and the whole picture comes into focus: the blur is for moving about, not for hiding the place
		const bool Look=Sp<90&&In.Move.IsNearlyZero()&&bGrounded;LookT=Look?FMath::Min(1.f,LookT+Dt*.9f):FMath::Max(0.f,LookT-Dt*1.6f);const float Deep=AUGHud::Blur<.25f?1e3f:AUGHud::Blur<.75f?2.6f*FMath::Lerp(1.f,3.2f,FMath::SmoothStep(.2f,1.f,LookT)):FMath::Lerp(1.f,2.4f,FMath::SmoothStep(.2f,1.f,LookT));
		S.DepthOfFieldFocalDistance=FocusD;S.DepthOfFieldFstop=FMath::Min(FStop*Deep,32.f);S.DepthOfFieldSensorWidth=AUGHud::Blur<.25f?2.f:95;S.bOverride_MotionBlurAmount=S.bOverride_MotionBlurMax=true;S.MotionBlurAmount=AUGHud::Smear?.20f:0;S.MotionBlurMax=AUGHud::Smear?2.2f:0;}
	if(bFree){Out.Location=FreeP;Out.Rotation=FreeR;Out.FOV=FreeFov;S.DepthOfFieldFocalDistance=FreeFocus;return;}if(auto*St=AStory::Get(GetWorld()))St->Cinema(Out,Dt);
}

static struct FJellyBot{FJellyBot(){UBot::Reads().Add(TEXT("inhouse"),[](const UWorld*W)->double{auto*J=Cast<AJelly>(UGameplayStatics::GetPlayerPawn(W,0));return J&&InHouse(J->Com())?1:0;});UBot::Reads().Add(TEXT("rescues"),[](const UWorld*)->double{return GRescues;});}} GJellyBot;
