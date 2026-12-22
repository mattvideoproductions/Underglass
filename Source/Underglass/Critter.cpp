#include "Critter.h"
#include "Story.h"
#include "Goo.h"
#include "Wet.h"
#include "Sound_.h"
#include "Underglass.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Bot.h"
#include "Engine/OverlapResult.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
static float RR(float a,float b){return FMath::FRandRange(a,b);}
ACritter::ACritter(){PrimaryActorTick.bCanEverTick=true;Root=CreateDefaultSubobject<USceneComponent>("Root");RootComponent=Root;Root->SetMobility(EComponentMobility::Movable);}
AJelly* ACritter::J()const{return Cast<AJelly>(UGameplayStatics::GetPlayerPawn(this,0));}
static FQuat Euler(const FVector&R){const FQuat x(FVector::ForwardVector,FMath::DegreesToRadians(R.X)),y(FVector::RightVector,FMath::DegreesToRadians(R.Y)),z(FVector::UpVector,FMath::DegreesToRadians(R.Z));const FQuat q=z*y*x;return FQuat(-q.X,q.Y,-q.Z,q.W);}
void ACritter::Rig(const TCHAR*Animal)
{
	FString S;if(!FFileHelper::LoadFileToString(S,*(FPaths::ProjectContentDir()/TEXT("Data/creatures.json")))){UE_LOG(LogUG,Error,TEXT("no creatures.json"));return;}TSharedPtr<FJsonObject> O;auto Rd=TJsonReaderFactory<>::Create(S);if(!FJsonSerializer::Deserialize(Rd,O))return;TArray<FTransform> Abs;
	for(auto&v:O->GetArrayField(Animal)){auto o=v->AsObject();auto V=[&](const TCHAR*k){auto&a=o->GetArrayField(k);return FVector(a[0]->AsNumber(),a[1]->AsNumber(),a[2]->AsNumber());};FPart p;p.Name=o->GetStringField(TEXT("part"));FString Par;if(o->TryGetStringField(TEXT("parent"),Par))if(auto*i=Ix.Find(Par))p.Parent=*i;
		const FVector q=V(TEXT("joint_position_m"))*100;FTransform A(Euler(V(TEXT("rest_rotation_deg"))),FVector(q.X,-q.Y,q.Z));const FTransform Pa=p.Parent>=0?Abs[p.Parent]:FTransform::Identity;p.Rel=A*Pa.Inverse();const FVector a=V(TEXT("joint_axis"));p.Axis=Pa.GetRotation().UnrotateVector(FVector(-a.X,a.Y,-a.Z)).GetSafeNormal();double c=0;if(o->TryGetNumberField(TEXT("curl_deg"),c))p.Curl=c;
		const TArray<TSharedPtr<FJsonValue>>*cr;if(o->TryGetArrayField(TEXT("curled_rotation_deg"),cr)){p.HasCurlQ=true;p.CurlQ=(Pa.GetRotation().Inverse()*Euler(FVector((*cr)[0]->AsNumber(),(*cr)[1]->AsNumber(),(*cr)[2]->AsNumber())));}
		const FString Mn=o->GetStringField(TEXT("mesh"));auto*C=NewObject<UStaticMeshComponent>(this);C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Mesh/%s.%s"),*Mn,*Mn)));C->SetMobility(EComponentMobility::Movable);C->SetGenerateOverlapEvents(false);C->SetupAttachment(Root);const bool Small=Mn.Contains("Leg")||Mn.Contains("Antenna")||Mn.Contains("Tarsus")||Mn.Contains("Wing");C->SetCollisionEnabled(Small?ECollisionEnabled::NoCollision:FString(Animal)==TEXT("beetle")?ECollisionEnabled::QueryAndPhysics:ECollisionEnabled::QueryOnly);C->SetGenerateOverlapEvents(false);C->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);if(o->GetBoolField(TEXT("mirror")))C->SetRelativeScale3D(FVector(1,-1,1));C->RegisterComponent();p.C=C;
		Ix.Add(p.Name,Parts.Num());Abs.Add(A);Parts.Add(p);}
	Home=GetActorLocation();Yaw=GetActorRotation().Yaw;Goal=Home;SetActorScale3D(FVector(Size));Pose();
}
// a creature steps past anything alive that is smaller than itself: a ladybird must never hold up a snail
void ACritter::Smaller(FCollisionQueryParams&Q)const{const double t=GetWorld()->GetTimeSeconds();if(t>NearAt){NearAt=t+.5+FMath::FRand()*.3;Near.Reset();for(TActorIterator<ACritter>It(GetWorld());It;++It)if(*It!=this&&It->SizeR<=SizeR&&FVector::DistSquared(It->GetActorLocation(),GetActorLocation())<FMath::Square(1400.f))Near.Add(*It);}for(auto&w:Near)if(auto*A=w.Get())Q.AddIgnoredActor(A);}
void ACritter::Pose()
{
	for(auto&p:Parts){FQuat q=p.Rel.GetRotation();if(p.HasCurlQ)q=FQuat::Slerp(q,p.CurlQ,CurlA);const float a=p.A+FMath::DegreesToRadians(p.Curl)*CurlA;FTransform L(FQuat(p.Axis,a)*p.Extra*q,p.Rel.GetLocation());p.W=p.Parent>=0?L*Parts[p.Parent].W:L;if(auto*C=p.C.Get())C->SetRelativeTransform(FTransform(p.W.GetRotation(),p.W.GetLocation(),C->GetRelativeScale3D()));}
}
bool ACritter::Feel(FVector&At,FVector&Nn,const FVector&F,float U,float D)const{FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(Critter),false,this);if(auto*j=J())Q.AddIgnoredActor((AActor*)j);Smaller(Q);const float r=FMath::Clamp(SizeR*.38f,7.f,70.f);if(!GetWorld()->SweepSingleByChannel(H,F+N*(U+r),F-N*D,FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(r),Q)||H.bStartPenetrating)return false;At=H.Location-N*r;Nn=H.ImpactNormal.Z>.97f?FVector::UpVector:FVector(H.ImpactNormal);return true;} // a foot, not a needle: it bridges the gaps between boards
bool ACritter::Walk(float Dt,const FVector&To,float Sp,float TR)
{
	const FVector Me=GetActorLocation();FVector d=To-Me;const float dist=d.Size2D();float want=FMath::RadiansToDegrees(FMath::Atan2(d.Y,d.X));
	// look where the feet would land; if that way is shut, fan out to the nearest open way and keep to that side for a while
	const float Ahead=FMath::Max(120*Size,SizeR+60);auto Open=[&](float y){const FVector f=FRotator(0,y,0).Vector();FVector a,n0;if(!Feel(a,n0,Me+f*Ahead,90,240)||n0.Z<.45f||a.Z-Me.Z>70*Size+20)return false;FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(CritterEye),false,this);if(auto*j=J())Q.AddIgnoredActor((AActor*)j);Smaller(Q);return !GetWorld()->SweepSingleByChannel(H,Me+N*(SizeR*.55f+45),Me+f*Ahead+N*(SizeR*.55f+45),FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(FMath::Max(16.f,SizeR*.42f)),Q);};
	SteerT-=Dt;EyeT-=Dt;if(EyeT<=0){EyeT=.12f;Steer=0;if(dist>Ahead*.8f&&!Open(want)){if(SteerT<=0){Side=FMath::FRand()<.5f?1.f:-1.f;SteerT=4;}bool got=false;for(int k=1;k<=6&&!got;k++)for(int s=0;s<2&&!got;s++){const float o=(s?-Side:Side)*k*28;if(Open(want+o)){Steer=o;if(s&&k<3)Side=-Side;got=true;}}if(!got)Steer=180;}}if(Force>0){Force-=Dt;Steer=SteerS=0;Climb=FMath::Max(Climb,.5f);}SteerS=FMath::FInterpTo(SteerS,Steer,Dt,3.2f*Smooth);want+=SteerS;
	const float dy=FMath::FindDeltaAngleDegrees(Yaw,want);const float ty=FMath::Clamp(dy,-TR*Dt,TR*Dt);Yaw+=ty;Turn=FMath::DegreesToRadians(ty/FMath::Max(Dt,.001f));const FVector F=FRotator(0,Yaw,0).Vector();const float go=Sp*FMath::Clamp(1-FMath::Abs(dy)/70.f,.0f,1.f);FVector Nx=Me+F*go*Dt;
	FVector A,n,A2,n2;Climb-=Dt;bool ok=Feel(A,n,Nx,Climb>0?190:70,Climb>0?420:160);if(ok&&!Feel(A2,n2,Nx+F*110*Size,90,200)){if(Climb>0)n2=n;else ok=false;}if(!ok||n.Z<(Climb>0?.12f:.45f)){Vel=FVector::ZeroVector;Gait+=Dt*FMath::Abs(Turn)*4;Stuck+=Dt;N=FMath::VInterpTo(N,FVector::UpVector,Dt,4).GetSafeNormal();if(Stuck>1.2f){Stuck=0;Climb=1.6f;return true;}return false;}Stuck=0;
	N=FMath::VInterpTo(N,(n+n2).GetSafeNormal(),Dt,7*Smooth).GetSafeNormal();Nx.Z=FMath::FInterpTo(Me.Z,A.Z,Dt,12*Smooth);Vel=(Nx-Me)/FMath::Max(Dt,.001f);const FVector X=(F-N*FVector::DotProduct(F,N)).GetSafeNormal();SetActorLocationAndRotation(Nx,FRotationMatrix::MakeFromXZ(X,N).ToQuat());Gait+=Dt*(go+FMath::Abs(Turn)*90)/(62*Size);return dist<90*Size;
}
void ACritter::Tick(float Dt){Super::Tick(Dt);T+=Dt;Clock+=Dt;}
// ---- woodlouse
void AWoodlouse::BeginPlay(){SizeR=46*Size;Super::BeginPlay();Rig(TEXT("woodlouse"));Clock=RR(0,9);T=RR(0,3);}
FVector AWoodlouse::SurfaceVelocity(const FVector&P)const{return S==Ball?BV:Super::SurfaceVelocity(P);}
void AWoodlouse::Struck(const FVector&P,const FVector&V,float Sp,bool F)
{
	if(S==Wander&&Sp>140){S=Curling;T=0;bAngry=false;UGSound(this,"woodlouse_curl",P,.8f);if(auto*St=AStory::Get(GetWorld()))St->Note("louse",TEXT("A woodlouse! They're cousins of crabs, you know. Wren told me."));}
	if(S==Ball)BV+=V*.75f+FVector(0,0,Sp*.10f);
}
void AWoodlouse::Load(const FVector&P,const FVector&I,float Dt){if(S==Ball)BV+=I/34.f;}
void AWoodlouse::Tick(float Dt)
{
	Super::Tick(Dt);Dt=FMath::Min(Dt,.033f);auto*j=J();if(!j)return;const FVector Me=GetActorLocation();const float dj=FVector::Dist(j->Com(),Me);if(dj>7000&&S==Wander)return;Cool-=Dt;const float R=62*Size;
	if(S==Wander)
	{
		if(FVector::Dist2D(Goal,Me)<100||T>9){T=0;Goal=Home+FVector(RR(-520,520),RR(-520,520),0);}const bool pause=FMath::Sin(Clock*.55f)>.72f;Vel=FVector::ZeroVector;if(!pause)if(Walk(Dt,Goal,125,85))T=9;
		for(int i=0;i<7;i++)for(int s=0;s<2;s++)if(auto*p=P(FString::Printf(TEXT("leg_%s%d"),s?TEXT("R"):TEXT("L"),i)))p->A=.42f*FMath::Sin(Gait*6.283f-i*.95f+s*3.14f);for(int s=0;s<2;s++)if(auto*p=P(s?TEXT("antenna_R"):TEXT("antenna_L")))p->A=.30f*FMath::Sin(Clock*(5.1f+s)+s*2)+.2f*FMath::Sin(Clock*1.3f+s);if(auto*h=P(TEXT("head")))h->A=.06f*FMath::Sin(Clock*2.1f);
		if(Cool<0&&dj<560&&j->Vel().Size()>420&&j->Size<1.6f){S=Curling;T=0;bAngry=RR(0,1)<.6f;UGSound(this,"woodlouse_curl",Me,.8f);}
	}
	else if(S==Curling){CurlA=FMath::FInterpConstantTo(CurlA,1,Dt,3.4f);Lift=CurlA*8;if(CurlA>=1){S=Ball;T=0;Pivot=FVector(28,0,20);BV=bAngry?(j->Com()-Me).GetSafeNormal2D()*980+FVector(0,0,120):FVector::ZeroVector;SetActorLocation(Me+N*R);Spin=GetActorQuat();}}
	else if(S==Ball)
	{
		// a real rolling ball: gravity, bounces, grip, spin from travel
		BV.Z-=980*Dt;FVector At=GetActorLocation();FVector Mv=BV*Dt;FCollisionQueryParams Q(SCENE_QUERY_STAT(Louse),false,this);Q.AddIgnoredActor(j);bool G=false;for(int k=0;k<3&&Mv.Size()>.01f;k++){FHitResult H;if(!GetWorld()->SweepSingleByChannel(H,At,At+Mv,FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(R),Q)){At+=Mv;break;}if(H.bStartPenetrating){At+=H.Normal*(H.PenetrationDepth+.5f);continue;}At=H.Location+H.ImpactNormal*.4f;const float vn=FVector::DotProduct(BV,H.ImpactNormal);if(H.ImpactNormal.Z>.6f)G=true;if(vn<-240)UGSound(this,"thud_wood",At,FMath::Min(1.f,-vn/900));if(auto*C=H.GetComponent())if(C->IsSimulatingPhysics())C->AddImpulseAtLocation(BV*26,H.ImpactPoint);BV-=H.ImpactNormal*vn*(vn<-120?1.36f:1.f);Mv=Mv*(1-H.Time);Mv-=H.ImpactNormal*FVector::DotProduct(Mv,H.ImpactNormal);}
		if(G)BV*=FMath::Exp(-.42f*Dt);const FVector Ax=FVector::CrossProduct(FVector::UpVector,BV);const float w=BV.Size2D()/R*Dt;if(Ax.Size()>1)Spin=FQuat(Ax.GetSafeNormal(),w)*Spin;SetActorLocationAndRotation(At,Spin);
		const FVector dv=j->Com()-At;if(bAngry&&Cool<0&&dv.Size()<R+50*j->Size+10&&(BV-j->Vel()).Size()>380){j->Hurt(At,430);Cool=1.6f;BV=-dv.GetSafeNormal()*260+FVector(0,0,180);bAngry=false;}
		if(T>3.2f&&BV.Size()<60&&dj>240){S=Uncurl;T=0;FVector A,n;N=FVector::UpVector;if(Feel(A,n,At,10,R+60)){SetActorLocationAndRotation(A,FRotator(0,Yaw,0));}}if(At.Z<-3400){SetActorLocation(Home);S=Uncurl;}
	}
	else if(S==Uncurl){CurlA=FMath::FInterpConstantTo(CurlA,0,Dt,.9f);if(CurlA<=0){S=Wander;Home=GetActorLocation();Cool=5;T=9;}}
	Pose();if(S==Ball)for(auto&p:Parts)if(auto*C=p.C.Get())C->AddRelativeLocation(-FVector(34,0,28));
}
// ---- snail
void ASnail::BeginPlay(){SizeR=80*Size;Smooth=.35f;Super::BeginPlay();Rig(TEXT("snail"));for(auto&p:Path)p*=1;Last=GetActorLocation();}
void ASnail::Struck(const FVector&P,const FVector&V,float S,bool F){const auto*Pj=J();const bool Top=Pj&&Pj->Com().Z>GetActorLocation().Z+70*Size;Shy=FMath::Min(Top?1.6f:4.5f,Shy+(Top?.3f:1.2f+S/300));if(auto*St=AStory::Get(GetWorld()))St->Note("snail",TEXT("Free ride on the snail! It's not fast, but the view's lovely."));}
void ASnail::Tick(float Dt)
{
	Super::Tick(Dt);auto*j=J();Shy=FMath::Max(0.f,Shy-Dt);if(Seen_.IsNearlyZero())Seen_=GetActorLocation();if(FVector::Dist(Seen_,GetActorLocation())>60){Gone+=FVector::Dist(Seen_,GetActorLocation());Seen_=GetActorLocation();}if(Path.Num()){if(Shy<2.2f)
	{
		if(Walk(Dt,Path[At],62,20)&&FVector::Dist2D(Path[At],GetActorLocation())<150*Size)At=(At+Way+Path.Num())%Path.Num();
		// no nearer for a while: something is in the road. Turn round and take the walk the other way
		const float d=FVector::Dist2D(Path[At],GetActorLocation());if(At!=WasAt){WasAt=At;Best=d;NoWay=0;}else if(d<Best-25){Best=d;NoWay=0;}else if((NoWay+=Dt)>7){NoWay=0;if(FVector::Dist2D(TurnAt,GetActorLocation())<90)Force=5;/* twice in one place: shut in, so push on through */TurnAt=GetActorLocation();Way=-Way;At=(At+Way+Path.Num())%Path.Num();WasAt=-1;Turns++;{FHitResult Hw;FCollisionQueryParams Qw(SCENE_QUERY_STAT(SnailWhy),false,this);Smaller(Qw);const FVector dw=(Path[(At-Way+Path.Num())%Path.Num()]-GetActorLocation()).GetSafeNormal2D();const bool hw=GetWorld()->SweepSingleByChannel(Hw,GetActorLocation()+FVector(0,0,SizeR*.55f+45),GetActorLocation()+FVector(0,0,SizeR*.55f+45)+dw*600,FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(FMath::Max(16.f,SizeR*.42f)),Qw);FVector fa,fn;const bool fl=Feel(fa,fn,GetActorLocation()+dw*200,90,240);UE_LOG(LogUG,Display,TEXT("snail blocked by %s at %.0f, floor ahead %d, radius %.0f"),hw?*GetNameSafe(Hw.GetActor()):TEXT("nothing"),Hw.Distance,(int)fl,SizeR);}UE_LOG(LogUG,Display,TEXT("snail turns round at %s, was going to %s, %.0f left"),*GetActorLocation().ToCompactString(),*Path[(At-Way+Path.Num())%Path.Num()].ToCompactString(),d);}
	}else Vel=FVector::ZeroVector;}
	const FVector Me=GetActorLocation();if(FVector::Dist(Me,Last)>45){Last=Me;if(auto*W=AWet::Get(GetWorld())){W->Add(Me-GetActorForwardVector()*150,110,.34f);W->Wipe(Me,150,.5f);}}
	ShyS=FMath::FInterpTo(ShyS,FMath::Clamp(Shy*.8f,0.f,1.f),Dt,Shy>.1f?3.5f:.9f);const float in=ShyS; // draws in, never snaps in
	for(int s=0;s<2;s++)if(auto*p=P(s?TEXT("eyestalk_R"):TEXT("eyestalk_L"))){p->A=-.9f*in+.16f*FMath::Sin(Clock*.9f+s*1.7f);const float k=1-.72f*in;float look=0;if(j){const FVector L=GetActorTransform().InverseTransformPosition(j->Com());if(L.Size()<900)look=FMath::Clamp((float)FMath::Atan2(L.Y,L.X),-.7f,.7f);}LookS=FMath::FInterpTo(LookS,look,Dt,1.1f);look=LookS;p->Extra=FQuat(FVector::UpVector,look*.6f*(1-in));if(auto*C=p->C.Get())C->SetRelativeScale3D(FVector(k,s?-k:k,k));}
	if(auto*p=P(TEXT("shell"))){p->A=.035f*FMath::Sin(Clock*1.15f)+.10f*in;}if(auto*b=P(TEXT("body")))if(auto*C=b->C.Get()){const float w=.018f*FMath::Sin(Clock*2.3f);C->SetRelativeScale3D(FVector((1+w)*(1-.16f*in),1-w*.5f,1+w*.6f));}Pose();
}
// ---- standpipe
AStandpipe::AStandpipe(){PrimaryActorTick.bCanEverTick=true;RootComponent=CreateDefaultSubobject<USceneComponent>("Root");RootComponent->SetMobility(EComponentMobility::Movable);}
void AStandpipe::BeginPlay()
{
	Super::BeginPlay();auto Add=[&](const TCHAR*N,FVector P,FRotator R){auto*C=NewObject<UStaticMeshComponent>(this);C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Mesh/%s.%s"),N,N)));C->SetMobility(EComponentMobility::Movable);C->SetGenerateOverlapEvents(false);C->SetupAttachment(RootComponent);C->SetRelativeLocationAndRotation(P,R);C->RegisterComponent();Bits.Add(C);};
	Add(TEXT("SM_PipeStraight"),FVector(0,0,480),FRotator(90,0,0));Add(TEXT("SM_Valve"),FVector(0,0,1090),FRotator(90,0,0));Add(TEXT("SM_PipeElbow"),FVector(-144,63,1560),FRotator(90,132.6f,0));Add(TEXT("SM_ValveWheel"),FVector(-318,0,1090),FRotator(90,0,0)); // the elbow sits down in the valve and looks at the fountain; the wheel sits on its stem
}
void AStandpipe::Ram(const FVector&V)
{
	Hits++;const FVector2D d=FVector2D(V).GetSafeNormal();LV+=d*2.6f;L0+=d*.045f;UGSound(this,"beetle_crash",GetActorLocation(),1);const FVector P=GetActorLocation()+FVector(0,0,140);if(auto*G=AGoo::Get(GetWorld()))G->Dust(P,-FVector(d.X,d.Y,-.3f).GetSafeNormal(),1100,30,60);if(auto*Li=ALitter::Get(GetWorld()))Li->Gust(P,900,420);
	if(auto*W=AWet::Get(GetWorld()))W->Pour(P+FVector(0,0,260),FVector(-d.X*330,-d.Y*330,240),Hits*26,Hits>=3?30.f:3.f);if(auto*S=AStory::Get(GetWorld())){if(Hits<3)S->Say(TEXT(""),Hits==1?TEXT("It moved! Do that again, you big grump!"):TEXT("It's nearly off! One more!"),3.5f);else S->Complete(AStory::Pipe,GetActorLocation()+FVector(0,0,400));}
}
void AStandpipe::Tick(float Dt){Super::Tick(Dt);Dt=FMath::Min(Dt,.033f);LV+=((L0-L)*260-LV*5)*Dt;L+=LV*Dt;const FVector A(-L.Y,L.X,0);SetActorRotation(FQuat(A.GetSafeNormal(),A.Size()));if(Hits>=3&&(Gush+=Dt)<14)if(auto*W=AWet::Get(GetWorld()))W->Pour(GetActorTransform().TransformPosition(FVector(-86-235,-217,1560)),FVector(-330,-300,40)*FMath::Min(1.f,(14-Gush)*.4f),60,Dt*1.5f);if(Bits.Num()>3&&Hits>=3)Bits[3]->AddLocalRotation(FRotator(0,Dt*140,0));}
// ---- stag beetle
void ABeetle::BeginPlay(){SizeR=190;Super::BeginPlay();Rig(TEXT("beetle"));for(TActorIterator<AStandpipe>It(GetWorld());It;++It)Pipe_=*It;}
bool ABeetle::Green(AActor*A){auto*M=A?A->FindComponentByClass<UStaticMeshComponent>():nullptr;if(!M||!M->GetStaticMesh())return false;const FString N_=M->GetStaticMesh()->GetName();for(const TCHAR*k:{TEXT("Fern"),TEXT("Plant"),TEXT("Broadleaf"),TEXT("Grass"),TEXT("Clover"),TEXT("Mint"),TEXT("Ivy"),TEXT("Strawberry"),TEXT("Dandelion")})if(N_.Contains(k)&&!N_.Contains(TEXT("PlantStand"))&&!N_.Contains(TEXT("Label")))return true;return false;}
// is there room for the whole of him here, horns and all?
bool ABeetle::Fits(const FVector&P,float Yw)
{
	FCollisionQueryParams Q(SCENE_QUERY_STAT(BeetleFit),false,this);Q.AddIgnoredActor((AActor*)J());Smaller(Q);TArray<FOverlapResult> O;GetWorld()->OverlapMultiByChannel(O,P+FVector(0,0,175),FRotator(0,Yw,0).Quaternion(),ECC_GameTraceChannel1,FCollisionShape::MakeBox(FVector(330,120,60)),Q);
	for(auto&o:O)if(o.bBlockingHit&&!Green(o.GetActor())&&!(o.GetComponent()&&o.GetComponent()->IsSimulatingPhysics()))return false;return true;
}
void ABeetle::PullFree()
{
	const FVector Me=GetActorLocation();float Best=1e9f;for(int r=0;r<9;r++)for(int k=0;k<16;k++)for(int y=0;y<4;y++){const FVector P=Me+FRotator(0,k*22.5f,0).Vector()*(90.f+r*150);const float Yw=Yaw+y*45.f;FVector A,n;if(FVector::Dist2D(P,Home)>Arena||!Feel(A,n,FVector(P.X,P.Y,Home.Z),200,400)||n.Z<.8f||FMath::Abs(A.Z-Home.Z)>160||!Fits(A,Yw))continue;const float c=FVector::Dist2D(A,Me)+y*60;if(c<Best){Best=c;FreeTo=A;FreeYaw=Yw;}}
	if(Best>1e8f){FreeTo=Home;FreeYaw=Yaw;}Freed++;UE_LOG(LogUG,Display,TEXT("beetle pulls free: %s to %s"),*Me.ToCompactString(),*FreeTo.ToCompactString());UGSound(this,"beetle_charge",Me,.6f,.8f);To(Free);
}
// room for a run-up: nothing solid within the first stretch
bool ABeetle::Run_(const FVector&d){const FVector Me=GetActorLocation();FCollisionQueryParams Q(SCENE_QUERY_STAT(BeetleRun),false,this);Q.AddIgnoredActor((AActor*)J());for(int k=0;k<4;k++){FHitResult H;if(!GetWorld()->SweepSingleByChannel(H,Me+d*180+FVector(0,0,130),Me+d*620+FVector(0,0,130),FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(85),Q)||(!H.bStartPenetrating&&H.ImpactNormal.Z>=.6f)||Cast<AStandpipe>(H.GetActor()))return true;if(!Green(H.GetActor())&&!(H.GetComponent()&&H.GetComponent()->IsSimulatingPhysics()))return false;Q.AddIgnoredActor(H.GetActor());}return true;}
void ABeetle::Struck(const FVector&P,const FVector&V,float Sp,bool F){if(S==Sleep&&Sp>120)To(Rouse);if(S==Dazed)T-=.0f;}
void ABeetle::Tick(float Dt)
{
	Super::Tick(Dt);Dt=FMath::Min(Dt,.033f);auto*j=J();if(!j||S==Gone)return;const FVector Me=GetActorLocation();const FVector D=j->Com()-Me;const float dj=D.Size2D();const bool In=FVector::Dist2D(j->Com(),Home)<Arena+500&&FMath::Abs(D.Z)<900;float JawTo=.05f,WingTo=0,Legs=1;auto*St=AStory::Get(GetWorld());
	// the fight must always finish: count how long he has been up without a ram, and fetch him back if he ever strands himself off his ground
	const AStandpipe*Pp=Pipe_.Get();const FVector Pa=Pp?Pp->GetActorLocation():Home;if(S!=Sleep&&S!=Leave&&In)Since+=Dt;
	LostT=(S==Stalk||S==Aim||S==Charge||S==Dazed)&&(FMath::Abs(Me.Z-Home.Z)>400||FVector::Dist2D(Me,Home)>Arena+1200)?LostT+Dt:0;if(LostT>6){LostT=0;Vel=FVector::ZeroVector;N=FVector::UpVector;SetActorLocationAndRotation(Home,FRotator(0,Yaw,0));To(Stalk);return;}
	if(St&&St->Done[AStory::Pipe]&&(S==Sleep||S==Rouse||S==Stalk||S==Aim)){To(Leave);return;}   // his part is over (a loaded save wakes him here)
	// wedged against something for a second and a half: he wrenches himself loose and steps back into the open
	if(S==Stalk||S==Aim||S==Dazed){if((FitT-=Dt)<0){FitT=.25f;Wedge=Fits(Me,Yaw)?FMath::Max(0.f,Wedge-.5f):Wedge+.25f;}if(Wedge>1.5f||Jam>=2){Wedge=0;Jam=0;PullFree();return;}}else Wedge=0;
	switch(S){
	case Free:{Legs=1;JawTo=.6f;WingTo=.35f;Gait+=Dt*2.2f;Vel=FVector::ZeroVector;const FVector d=FreeTo-Me;const float Go=FMath::Min((float)d.Size(),300*Dt);SetActorLocation(Me+d.GetSafeNormal()*Go);Yaw+=FMath::Clamp((float)FMath::FindDeltaAngleDegrees(Yaw,FreeYaw),-90*Dt,90*Dt);SetActorRotation(FRotator(0,Yaw+3*FMath::Sin(Clock*31),0));N=FVector::UpVector;if(FMath::Fmod(T,.25f)<Dt)if(auto*G=AGoo::Get(GetWorld()))G->Dust(Me+FVector(0,0,40),FVector::UpVector,420,5,50);if(d.Size()<12||T>8){SetActorLocation(FreeTo);To(Stalk);}break;}
	case Sleep:Vel=FVector::ZeroVector;Legs=0;if(In&&(dj<900||(Pp&&FVector::Dist2D(j->Com(),Pa)<900&&FVector::Dist2D(j->Com(),Home)<Arena+200)))To(Rouse);break;
	case Rouse:Legs=0;JawTo=.45f;WingTo=T>.5f&&T<1.2f?.5f:0;if(T-Dt<=0){UGSound(this,"beetle_charge",Me,.7f);if(St){St->Say(TEXT("STAG BEETLE"),TEXT("Look at those JAWS! I'm not fighting that. But I bet it could shift a rusty pipe."),5);St->Shot(Me+GetActorForwardVector()*820+FVector(0,190,430),Me+GetActorForwardVector()*60+FVector(0,0,110),3.2f);}}if(T>3.4f)To(Stalk);break;
	case Stalk:{if(!In){Walk(Dt,Home,260,60);if(FVector::Dist2D(Me,Home)<200)To(Sleep);break;}FVector Sdw=FVector::CrossProduct(D.GetSafeNormal2D(),FVector::UpVector);FVector Go=j->Com()-D.GetSafeNormal2D()*(dj<650?1100:750)+Sdw*(FMath::Sin(Clock*.37f)*420);{FVector h=Go-Home;h.Z=0;if(h.Size()>Arena*.85f)Go=Home+h.GetSafeNormal()*Arena*.85f;}if(Since>55&&Pp&&FVector::Dist2D(j->Com(),Pa)<1100){Go=j->Com()+(j->Com()-Pa).GetSafeNormal2D()*750;FVector h=Go-Home;h.Z=0;if(h.Size()>Arena*.85f)Go=Home+h.GetSafeNormal()*Arena*.85f;} /* long enough: he squares up with the pipe behind you */ /* he keeps to his own ground */Walk(Dt,Go,dj>1500?430:330,110);JawTo=.18f+.12f*FMath::Sin(Clock*3);if(T>1.7f&&dj<1700&&dj>420&&(FVector::Dist2D(Me,Home)<Arena+250||T>6)&&Run_(D.GetSafeNormal2D())){FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(BeetleEye),false,this);Q.AddIgnoredActor((AActor*)j);if(!GetWorld()->LineTraceSingleByChannel(H,Me+FVector(0,0,190),j->Com()+FVector(0,0,60),ECC_GameTraceChannel1,Q)||Cast<AStandpipe>(H.GetActor()))To(Aim); /* hiding behind the pipe is the right idea */else if((SeenT+=Dt)>1.5f){SeenT=0;UE_LOG(LogUG,Display,TEXT("beetle view blocked by %s dj=%.0f"),*GetNameSafe(H.GetActor()),dj);}}if(S==Stalk&&T>7&&dj<2600)To(Aim); /* never waits for ever for a perfect line */ break;}
	case Aim:{const float w=FMath::RadiansToDegrees(FMath::Atan2(D.Y,D.X));const float dy=FMath::Clamp((float)FMath::FindDeltaAngleDegrees(Yaw,w),-210*Dt,210*Dt);if(T<.75f)Yaw+=dy;SetActorRotation(FRotationMatrix::MakeFromXZ(FRotator(0,Yaw,0).Vector(),N).ToQuat());Gait+=Dt*(T<.75f?1.8f:0);JawTo=.75f;WingTo=.55f+.1f*FMath::Sin(Clock*60);Vel=FVector::ZeroVector;if(T-Dt<=0)UGSound(this,"beetle_charge",Me,1);if(T>1.05f){Dir=FRotator(0,Yaw,0).Vector();bHit=false;
		if(Since>55&&Pp&&FVector::Dist2D(Me,Pa)<2800){const FVector Tp=(Pa-Me).GetSafeNormal2D();if(FVector::DotProduct(Dir,Tp)>(Since>110?0.0:0.77)){Dir=Tp;Yaw=Tp.Rotation().Yaw;SetActorRotation(FRotationMatrix::MakeFromXZ(Tp,N).ToQuat());}}
		To(Charge);}break;}
	case Charge:{JawTo=.62f;WingTo=.25f;const float Sp=FMath::Min(1750.f,500+T*2600);FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(Beetle),false,this);Q.AddIgnoredActor(j);const FVector Nose=Me+Dir*380+FVector(0,0,130);for(AActor*g:Greens)Q.AddIgnoredActor(g);bool Stop=GetWorld()->SweepSingleByChannel(H,Nose-Dir*200,Nose+Dir*(Sp*Dt+30),FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(85),Q)&&H.ImpactNormal.Z<.6f;
		if(Stop&&Green(H.GetActor())){Greens.AddUnique(H.GetActor());Stop=false;UGSound(this,"leaf_brush",H.ImpactPoint,1);if(auto*Li=ALitter::Get(GetWorld()))Li->Gust(H.ImpactPoint,500,260);}   // leaves are not walls to him
		if(Stop&&H.GetComponent()&&H.GetComponent()->IsSimulatingPhysics()){H.GetComponent()->AddImpulseAtLocation(Dir*Sp*160+FVector(0,0,20000),H.ImpactPoint);if(auto*Pr=Cast<AUGProp>(H.GetActor()))Pr->Struck(H.ImpactPoint,Dir*Sp,Sp,true);Stop=H.GetComponent()->GetMass()>400;}
		if(!Stop){FVector A,n;FVector Nx=Me+Dir*Sp*Dt;if(Feel(A,n,Nx,120,220)){Nx.Z=FMath::FInterpTo(Me.Z,A.Z,Dt,14);Vel=Dir*Sp;SetActorLocation(Nx);Gait+=Dt*Sp/170;Step+=Dt;if(Step>.09f){Step=0;if(auto*G=AGoo::Get(GetWorld()))G->Dust(Me-Dir*200+FVector(0,0,10),FVector::UpVector,520,3,46);}}else Stop=true;}
		if(!bHit&&(j->Com()-(Me+Dir*300)).Size()<210+50*j->Size){bHit=true;j->Hurt(Me-Dir*200,1050);UGSound(this,"beetle_crash",Me,.5f);}
		if(Stop){Jam=T<.12f?Jam+1:0;UE_LOG(LogUG,Display,TEXT("beetle charge ended on %s %s"),*GetNameSafe(H.GetActor()),*GetNameSafe(H.GetComponent()));Vel=FVector::ZeroVector;if(auto*Pi=Cast<AStandpipe>(H.GetActor())){Pi->Ram(Dir*Sp);Since=0;if(Pi->Hits>=3){To(Leave);break;}}else{UGSound(this,"beetle_crash",Me,.8f);if(auto*G=AGoo::Get(GetWorld()))G->Dust(Nose,-Dir,800,18,50);}To(Dazed);}else if(T>1.9f||(T>.35f&&FVector::Dist2D(Me+Dir*200,Home)>Arena+700))To(Stalk);break;}
	case Dazed:Vel=FVector::ZeroVector;JawTo=.3f+.2f*FMath::Sin(Clock*9);WingTo=.12f;Legs=.25f;Gait+=Dt*.9f;if(T<1.1f){const FVector Bk=Me-Dir*Dt*260*(1.1f-T);FVector A,n;if(Feel(A,n,Bk,120,220)&&n.Z>.8f)SetActorLocation(FVector(Bk.X,Bk.Y,FMath::FInterpTo(Me.Z,A.Z,Dt,10)));} /* the bang throws him back off it */if(T>2.6f)To(Stalk);break;
	case Leave:{WingTo=1;JawTo=.1f;if(T>1.1f){const float a=T-1.1f;SetActorLocation(Me+(FVector(-.5f,.35f,0)*380*FMath::Min(a,2.f)+FVector(0,0,520*FMath::Min(1.f,a)))*Dt);SetActorRotation(FRotator(18*FMath::Min(1.f,a),Yaw+3*FMath::Sin(Clock*2),0));if(T<2.5f&&FMath::Fmod(T,.1f)<Dt)if(auto*L=ALitter::Get(GetWorld()))L->Gust(FVector(Me.X,Me.Y,Home.Z),900,260);}Legs=.3f;if(T>14){SetActorHiddenInGame(true);SetActorEnableCollision(false);To(Gone);}break;}default:break;}
	Jaw=FMath::FInterpTo(Jaw,JawTo,Dt,9);Wing=FMath::FInterpTo(Wing,WingTo,Dt,6);for(int s=0;s<2;s++){const TCHAR*L=s?TEXT("R"):TEXT("L");auto A=[&](const TCHAR*n,float a){if(auto*p=P(FString::Printf(TEXT("%s_%s"),n,L)))p->A=a;};A(TEXT("mandible"),Jaw*.6f);A(TEXT("elytron"),Wing*1.15f);A(TEXT("wing"),Wing*1.35f+(S==Leave&&T>.9f?.75f*FMath::Sin(Clock*190):0));A(TEXT("antenna"),.25f*FMath::Sin(Clock*2.3f+s*2));
		for(int i=0;i<3;i++){const float ph=Gait*6.283f+((i+s)%2)*3.1416f;if(auto*p=P(FString::Printf(TEXT("femur_%s%d"),L,i))){p->A=.34f*Legs*FMath::Sin(ph);}if(auto*p=P(FString::Printf(TEXT("tibia_%s%d"),L,i)))p->A=-.30f*Legs*FMath::Max(0.f,FMath::Cos(ph))-(S==Leave&&T>1.1f?.5f:0);}}
	if(auto*h=P(TEXT("head")))h->A=(S==Charge?.10f:.03f*FMath::Sin(Clock*1.7f));Pose();
}

// for the test player: wedge the beetle where Matt found it, and count what the snail does
static struct FCritterBot{FCritterBot(){
	UBot::Words().Add(TEXT("wedge"),[](UWorld*W,const TArray<FString>&A){for(TActorIterator<ABeetle>It(W);It;++It)It->Wedged(FVector(FCString::Atof(*A[0]),FCString::Atof(*A[1]),FCString::Atof(*A[2])),FCString::Atof(*A[3]));});
	UBot::Reads().Add(TEXT("freed"),[](const UWorld*W)->double{for(TActorIterator<ABeetle>It(W);It;++It)return It->Freed;return -1;});
	UBot::Reads().Add(TEXT("snailway"),[](const UWorld*W)->double{double m=1e9;for(TActorIterator<ASnail>It(W);It;++It)m=FMath::Min(m,(double)It->Gone);return m;});
	UBot::Reads().Add(TEXT("snailturns"),[](const UWorld*W)->double{double m=0;for(TActorIterator<ASnail>It(W);It;++It)m+=It->Turns;return m;});
}} GCritterBot;
