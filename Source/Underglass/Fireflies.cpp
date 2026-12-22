#include "Fireflies.h"
#include "Living.h"
#include "Critter.h"
#include "Goo.h"
#include "Sound_.h"
#include "Bot.h"
#include "Underglass.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Engine/OverlapResult.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"

static constexpr int32 NFly=24;
static constexpr float JarS=.6f,JarLen=331,JarR=108,InR=96,Body=.8f;
static UStaticMesh* FfMesh(const TCHAR*Dir,const TCHAR*Nm){return LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("%s/%s.%s"),Dir,Nm,Nm),nullptr,LOAD_NoWarn|LOAD_Quiet);}
static UStaticMesh* FfToy(const TCHAR*Nm){return FfMesh(TEXT("/Game/Lanes/toysa"),Nm);}

AFireflies::AFireflies(){PrimaryActorTick.bCanEverTick=true;RootComponent=CreateDefaultSubobject<USceneComponent>("Root");}
void AFireflies::BeginPlay()
{
	Super::BeginPlay();UWorld*W=GetWorld();
	const FRotator Lie(90,GetActorRotation().Yaw,0);Axis=Lie.RotateVector(FVector::UpVector).GetSafeNormal();const FVector Base=GetActorLocation()+FVector(0,0,JarR+1);Mouth=Base+Axis*JarLen;
	const FTransform T(Lie,Base,FVector(JarS));
	Jar=W->SpawnActorDeferred<AUGProp>(AUGProp::StaticClass(),T);
	if(Jar){Jar->Mesh->SetStaticMesh(FfMesh(TEXT("/Game/Mesh"),TEXT("SM_Jar")));Jar->bFixed=true;Jar->Stuff="glass";Jar->Pieces=TEXT("Jar");Jar->BreakSpeed=560;Jar->bOnlyFrostBreaks=true;UGameplayStatics::FinishSpawningActor(Jar,T);
		if(auto*M=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Lanes/toysa/MI_toy_jarglass.MI_toy_jarglass")))Jar->Mesh->SetMaterial(0,M);Jar->Mesh->ComponentTags.Add("Glass");Jar->OnBroke.AddWeakLambda(this,[this](AUGProp*){Shatter();});
		for(const TCHAR*Nm:{TEXT("SM_ToyJarTie"),TEXT("SM_ToyJarLabel")}){auto*C=NewObject<UStaticMeshComponent>(this);C->SetStaticMesh(FfToy(Nm));C->SetMobility(EComponentMobility::Movable);C->SetupAttachment(Jar->Mesh);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->RegisterComponent();Trim.Add(C);}}
	Cork=NewObject<UStaticMeshComponent>(this);Cork->SetStaticMesh(FfMesh(TEXT("/Game/Mesh"),TEXT("SM_Cork")));Cork->SetMobility(EComponentMobility::Movable);Cork->SetupAttachment(RootComponent);Cork->SetCollisionProfileName("BlockAllDynamic");Cork->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);Cork->RegisterComponent();
	Cork->SetWorldScale3D(FVector(1.55f,1.55f,1.f));Cork->SetWorldLocationAndRotation(Mouth-Axis*48,Lie);
	auto Ism=[&](const TCHAR*Nm,int Data){auto*I=NewObject<UInstancedStaticMeshComponent>(this);I->SetupAttachment(RootComponent);I->SetStaticMesh(FfToy(Nm));I->SetCollisionEnabled(ECollisionEnabled::NoCollision);I->SetCastShadow(false);I->NumCustomDataFloats=Data;I->RegisterComponent();I->SetHasPerInstancePrevTransforms(true);return I;};
	Fly=Ism(TEXT("SM_ToyFirefly"),1);Rest=Ism(TEXT("SM_ToyFireflyRest"),1);Wing=Ism(TEXT("SM_ToyWings"),0);
	for(int i=0;i<3;i++){auto*L=NewObject<UPointLightComponent>(this);L->SetupAttachment(RootComponent);L->SetIntensity(0);L->SetAttenuationRadius(520);L->SetLightColor(FLinearColor(.62f,1.f,.16f));L->SetCastShadows(false);L->SetSourceRadius(14);L->RegisterComponent();Lamp.Add(L);}
	FRandomStream R(91);F.SetNum(NFly);
	for(int i=0;i<NFly;i++){auto&Y=F[i];Y.Phase=R.FRandRange(0,4);Y.Period=R.FRandRange(2.2f,4.2f);Y.S=R.FRandRange(34,250);const bool Low=i%4!=0;Y.A=Low?R.FRandRange(-1.f,1.f):R.FRandRange(-3.1f,3.1f);Y.Spin=R.FRand()<.5f?-1.f:1.f;FVector Up;Y.P=Inside(Y,Up);Y.Up=Up;Y.V=Axis;
		const FTransform Z(FQuat::Identity,Y.P,FVector(.0001f));Fly->AddInstance(Z,true);Rest->AddInstance(Z,true);Wing->AddInstance(Z,true);}
}
FVector AFireflies::Inside(const FFly&Y,FVector&Up)const
{
	// A is measured from straight down, round the glass
	const FVector Side=FVector::CrossProduct(Axis,FVector::UpVector).GetSafeNormal();const FVector Rad=FVector::UpVector*-FMath::Cos(Y.A)+Side*FMath::Sin(Y.A);Up=-Rad;return Mouth-Axis*(JarLen-Y.S)+Rad*(InR-5);
}
bool AFireflies::Dark(const FVector&P)const{return P.Z<-150&&FMath::Abs(P.X)<3800&&FMath::Abs(P.Y)<2100;}
void AFireflies::Open(const FVector&Vel)
{
	if(bOpen)return;bOpen=true;Company=90;LastDark=Mouth+Axis*220;UGSound(this,"jar_cork",Mouth,1);if(J.IsValid())J->LookAt=Mouth;
	UE_LOG(LogUG,Display,TEXT("jar opened at %.1f, hit %.0f"),Clock,CorkHit);
	// a square blow drives the cork home into the jar; a glancing one wrenches it out. Either way it is a real loose cork after this
	const float Sq=FVector::DotProduct(Vel.GetSafeNormal(),-Axis);const bool In=Sq>.8f&&!bShattered;const FTransform T(Cork->GetComponentQuat(),In?Mouth-Axis*190-FVector(0,0,40):Cork->GetComponentLocation()+Axis*30,FVector(1.55f,1.55f,1.f));
	if(auto*C=GetWorld()->SpawnActorDeferred<AUGProp>(AUGProp::StaticClass(),T)){C->Mesh->SetStaticMesh(Cork->GetStaticMesh());C->Mass=4;C->Stuff="wood";UGameplayStatics::FinishSpawningActor(C,T);C->Tags.Add("Hold");C->Mesh->ComponentTags.Add("Hold");
		const FVector Side=FVector::CrossProduct(Axis,FVector::UpVector)*FMath::Sign(FVector::DotProduct(Vel,FVector::CrossProduct(Axis,FVector::UpVector))+.01f);
		C->Mesh->SetPhysicsLinearVelocity(In?-Axis*320:Axis*240+Side*220+FVector(0,0,230));C->Mesh->SetPhysicsAngularVelocityInDegrees(FMath::VRand()*(In?220:620));}
	Cork->DestroyComponent();Cork=nullptr;if(auto*G=AGoo::Get(GetWorld()))G->Dust(Mouth,Axis,230,14,22,FLinearColor(.6f,.5f,.35f));
	for(int i=0;i<NFly;i++)F[i].Release=.12f+i*.075f;
}
void AFireflies::Shatter()
{
	if(bShattered)return;bShattered=true;for(auto&C:Trim)C->SetVisibility(false);const bool Was=bOpen;Open(J.IsValid()?J->Vel():FVector::ZeroVector);if(!Was)UE_LOG(LogUG,Display,TEXT("jar cracked"));
	for(auto&Y:F)if(Y.St==Caged){Y.St=Flying;Y.V=(Y.P-(Mouth-Axis*165))*3+FVector(0,0,240)+FMath::VRand()*180;Y.Flash=1;}
}
void AFireflies::Settle()
{
	// down onto the foxfire, a few to a cap
	// caps on the same level as their friend and near him, so he can watch them come down; only then anything further
	FVector C=FVector::ZeroVector;for(auto&Y:F)C+=Y.P;C/=NFly;if(J.IsValid()&&Dark(J->Com()))C=J->Com();TArray<AMushroom*> M;for(TActorIterator<AMushroom>It(GetWorld());It;++It)if(It->bGlows&&FVector::Dist(It->GetActorLocation(),C)<3000)M.Add(*It);
	auto Far=[&](const AMushroom&a){const FVector d=a.GetActorLocation()-C;return d.Size2D()+4*FMath::Max(0.f,FMath::Abs((float)d.Z)-150);};M.Sort([&](const AMushroom&a,const AMushroom&b){return Far(a)<Far(b);});if(M.Num()>5)M.SetNum(5);
	for(auto*U:M)UE_LOG(LogUG,Display,TEXT("fireflies cap at %s"),*U->Mesh->Bounds.Origin.ToCompactString());
	Company=0;for(int i=0;i<NFly;i++){auto&Y=F[i];if(Y.St!=Flying)continue;Y.St=Landing;
		if(M.Num()){AMushroom*U=M[i%M.Num()];const FBoxSphereBounds B=U->Mesh->Bounds;const float a=i*2.399f,r=B.BoxExtent.X*(.25f+.5f*((i*7)%10)/10.f);const FVector Top=B.Origin+FVector(FMath::Cos(a)*r,FMath::Sin(a)*r,B.BoxExtent.Z+80);
			FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(FlyCap),true,this);if(U->Mesh->LineTraceComponent(H,Top,Top-FVector(0,0,B.BoxExtent.Z*2+90),Q)){Y.Goal=H.ImpactPoint+H.ImpactNormal*7;Y.Up=H.ImpactNormal;}else{Y.Goal=B.Origin+FVector(0,0,B.BoxExtent.Z+8);Y.Up=FVector::UpVector;}Y.Cap=U;}
		else{Y.Goal=Y.P-FVector(0,0,150);FHitResult H;if(GetWorld()->LineTraceSingleByChannel(H,Y.P,Y.P-FVector(0,0,900),ECC_GameTraceChannel1)){Y.Goal=H.ImpactPoint+H.ImpactNormal*7;Y.Up=H.ImpactNormal;}Y.Cap=nullptr;}}
	UE_LOG(LogUG,Display,TEXT("fireflies settling on %d caps"),M.Num());Again=6;
}
void AFireflies::Tick(float Dt)
{
	Super::Tick(Dt);if(!J.IsValid()){J=Cast<AJelly>(UGameplayStatics::GetPlayerPawn(this,0));return;}
	if(!bBound){bBound=true;J->OnEvent.AddWeakLambda(this,[this](const FJellyEvent&E){if(E.Kind==FJellyEvent::Hurt)Hurt=3;if(E.Kind==FJellyEvent::Splat&&!bOpen&&Jar&&FVector::Dist(E.P,Mouth-Axis*165)<260+50*J->Size)for(auto&Y:F){Y.Flash=1;Y.V=FMath::VRand()*200;Y.Spin=-Y.Spin;Y.S=FMath::Clamp(Y.S+FMath::FRandRange(-70.f,70.f),34.f,250.f);}});}
	const double t0=FPlatformTime::Seconds();Dt=FMath::Min(Dt,.033f);Clock+=Dt;Frame++;const FVector C=J->Com(),Vj=J->Vel();const float JR=50*J->Size;
	FVector Mid=FVector::ZeroVector;for(auto&Y:F)Mid+=Y.P;Mid/=NFly;
	if(FVector::Dist(C,Mid)>4800&&!(bOpen&&Company>0)){CostSum+=(FPlatformTime::Seconds()-t0)*1000;CostN++;PrevV=Vj;return;}
	Hurt-=Dt;Again-=Dt;
	// calling: clench and they answer a moment later, all at once. A glowing jelly gets them blinking in step
	if(J->In.Clench&&!bWasClench&&FVector::Dist(C,Mid)<1300)Call=.28f;bWasClench=J->In.Clench;if(Call>0){Call-=Dt;if(Call<=0)for(auto&Y:F)Y.Flash=1;}
	Sync=FMath::FInterpTo(Sync,(J->Essence==EEssence::Glow&&FVector::Dist(C,Mid)<1300)?1.f:0.f,Dt,1.2f);
	// the cork and the glass
	if(!bOpen&&Cork)
	{
		const FVector A=Mouth,B=Mouth+Axis*84;const FVector On=FMath::ClosestPointOnSegment(C,A,B);const float d=FVector::Dist(C,On);
		if(d<JR*1.08f+80){const FVector n=(On-C).GetSafeNormal();const float v=FMath::Max3(0.f,(float)FVector::DotProduct(PrevV,n),(float)FVector::DotProduct(Vj,n));
			const float Need=FMath::Clamp(900*FMath::Pow(J->Size,-.7f),340.f,1300.f);if(v>60){CorkHit=FMath::Max(CorkHit,v);CorkW+=v*.004f;for(auto&Y:F)Y.Flash=FMath::Max(Y.Flash,FMath::Min(1.f,v/500));}
			if(v>Need){CorkHit=v;Open(PrevV.Size()>Vj.Size()?PrevV:Vj);}}
		if(Cork){CorkW+=(-CorkA*420-CorkW*6)*Dt;CorkA+=CorkW*Dt;CorkA=FMath::Clamp(CorkA,-.25f,.25f);Cork->SetWorldRotation(FQuat(FVector::CrossProduct(Axis,FVector::UpVector).GetSafeNormal(),CorkA)*FRotator(90,GetActorRotation().Yaw,0).Quaternion());}
	}
	// against the glass: they come to look at whoever is looking
	const FVector Belly=Mouth-Axis*165;const bool Near=!bOpen&&FVector::Dist(C,Belly)<JarR+JR+170;
	// flock
	const bool bDark=Dark(C);if(bDark&&bOpen)LastDark=C;
	if(Company>0&&Out>0){if(bDark)Company-=Dt;else Company-=Dt*.35f;if(Company<=0)Settle();}
	if(bOpen&&Company<=0&&Again<=0&&bDark){for(auto&Y:F)if((Y.St==Landed||Y.St==Landing)&&FVector::Dist(C,Y.P)<430+JR){Company=90;for(auto&Z:F)if(Z.St==Landed||Z.St==Landing){Z.St=Flying;Z.V=FVector(0,0,160)+FMath::VRand()*120;Z.Flash=1;}break;}}
	static TArray<TWeakObjectPtr<AActor>> Foes;if(Frame%60==1){Foes.Reset();for(TActorIterator<ABeetle>It(GetWorld());It;++It)Foes.Add(*It);for(TActorIterator<AWoodlouse>It(GetWorld());It;++It)Foes.Add(*It);}
	bool Afraid=false;for(auto&E:Foes)if(E.IsValid()&&FVector::Dist(E->GetActorLocation(),C)<(E->IsA<ABeetle>()?900:330)+JR){Afraid=true;break;}
	const bool Lie=J->Melt>.6f&&Vj.Size()<60;const FVector Anchor=bDark?C+FVector(0,0,55+55*J->Size):LastDark+FVector(0,0,110);
	Out=0;Settled=0;float Sum=0;FCollisionQueryParams Q(SCENE_QUERY_STAT(Fly),false,this);Q.AddIgnoredActor(J.Get());
	float Grp[3]={0,0,0};FVector Gp[3]={FVector::ZeroVector,FVector::ZeroVector,FVector::ZeroVector};int32 Gn[3]={0,0,0};
	for(int i=0;i<NFly;i++)
	{
		auto&Y=F[i];FVector Up=FVector::UpVector,Fw=Y.V;bool bWings=false,bSit=false;
		if(Y.St==Caged)
		{
			if(bOpen&&Y.Release<=0){ // out through the neck in a stream
				const FVector To=Mouth+Axis*70-Y.P;Y.V=FMath::VInterpTo(Y.V,To.GetSafeNormal()*520,Dt,6);Y.P+=Y.V*Dt;bWings=true;if(FVector::DotProduct(Y.P-Mouth,Axis)>40||To.Size()<40){Y.St=Flying;Y.V+=FMath::VRand()*140;Y.Flash=1;}Fw=Y.V;}
			else{Y.Release-=bOpen?Dt:0;const bool Hover=i%5==0;const float Walk=(10+(i%3)*7)*(Y.Flash>.3f?3.f:1.f);const float Turn=FMath::Sin(Clock*.7f+i*2.1f);
				Y.S+=Walk*Y.Spin*FMath::Cos(Turn)*Dt;Y.A+=Walk*FMath::Sin(Turn)*Dt/InR;if(Y.S<34||Y.S>252){Y.Spin=-Y.Spin;Y.S=FMath::Clamp(Y.S,34.f,252.f);}
				if(Near){const FVector L=C-Belly;Y.S=FMath::FInterpTo(Y.S,FMath::Clamp((float)FVector::DotProduct(L,Axis)+165+((i%7)-3)*16.f,34.f,252.f),Dt,.9f);const FVector Sd=FVector::CrossProduct(Axis,FVector::UpVector).GetSafeNormal();Y.A=FMath::FInterpTo(Y.A,FMath::Clamp((float)FMath::Atan2(FVector::DotProduct(L,Sd),-L.Z),-2.2f,2.2f)+((i%5)-2)*.16f,Dt,.9f);}
				const FVector Was=Y.P;FVector Want=Inside(Y,Up);if(Hover){Want+=Up*(45+25*FMath::Sin(Clock*1.9f+i));bWings=true;}else bSit=true;Y.P=FMath::VInterpTo(Y.P,Want,Dt,5);const FVector Mv=Y.P-Was;if(Mv.SizeSquared()>.01f)Y.V=FMath::VInterpTo(Y.V,Mv/Dt,Dt,6);Fw=Y.V;}
		}
		else if(Y.St==Flying)
		{
			Out++;bWings=true;Sum+=FVector::Dist(Y.P,C);
			const float a=Clock*(.55f+(i%5)*.13f)*(i&1?1:-1)+i*2.39996f;float rr=(95+80*J->Size)*(.55f+.75f*((i*13)%24)/24.f);if(Afraid)rr*=.42f;
			FVector T=Anchor+FVector(FMath::Cos(a)*rr,FMath::Sin(a)*rr,FMath::Sin(Clock*1.3f+i)*42+((i%5)-2)*24.f);
			if(Lie){const float b=i*2.39996f,r=JR*1.5f*FMath::Sqrt((i+1.f)/NFly);T=C+FVector(FMath::Cos(b)*r,FMath::Sin(b)*r,JR*.28f+9);} // lie flat and they come down to drink off you
			const FVector To=T-Y.P;FVector Ac=To*(Lie?14.f:5.f)-Y.V*(Lie?6.f:2.6f)+FMath::VRand()*(Lie?30.f:420.f);
			for(int k=0;k<NFly;k++){if(k==i||F[k].St!=Flying)continue;const FVector d=Y.P-F[k].P;const float l2=d.SizeSquared();if(l2<52*52&&l2>1)Ac+=d/FMath::Sqrt(l2)*(52-FMath::Sqrt(l2))*16;}
			if(Vj.Z>250&&To.Size()<600){const FVector R2=(Y.P-C).GetSafeNormal2D();Ac+=FVector(-R2.Y,R2.X,0)*1900+FVector(0,0,900);} // swirl up with the jump
			Y.V+=Ac*Dt;Y.V=Y.V.GetClampedToMaxSize(To.Size()>800?1250.f:620.f);
			FVector Nx=Y.P+Y.V*Dt;const FVector d=Nx-C;const float l=d.Size();const float Keep=Lie?0:JR+34;if(l<Keep){const FVector n=d/FMath::Max(1.f,l);Nx=C+n*Keep;Y.V-=n*FMath::Min(0.f,(float)FVector::DotProduct(Y.V,n))*1.6f;}
			if((Frame+i)%5==0){FHitResult H;if(GetWorld()->LineTraceSingleByChannel(H,Y.P,Y.P+Y.V*.12f,ECC_GameTraceChannel1,Q)){Y.V=Y.V.MirrorByVector(H.ImpactNormal)*.45f+H.ImpactNormal*90;Nx=Y.P+Y.V*Dt;}}
			Y.P=Nx;Fw=Y.V;if(Lie&&To.Size()<14){bWings=false;bSit=true;Up=(Y.P-C).GetSafeNormal();}
		}
		else if(Y.St==Landing)
		{
			Out++;bWings=true;Sum+=FVector::Dist(Y.P,C);const FVector To=Y.Goal-Y.P;Y.V=FMath::VInterpTo(Y.V,To.GetSafeNormal()*FMath::Min(520.f,(float)To.Size()*2.4f+40),Dt,3.5f);Y.P+=Y.V*Dt;Fw=Y.V;
			if(To.Size()<12){Y.St=Landed;Y.P=Y.Goal;Y.V=FVector::CrossProduct(Y.Up,FMath::VRand()).GetSafeNormal();Y.Flash=1;if(Y.Cap.IsValid()&&Y.Cap->Glow<=0){Y.Cap->Glow=1;UGSound(this,"bloom",Y.P,.3f,1.6f);}}
		}
		else{Out++;Settled++;Sum+=FVector::Dist(Y.P,C);bSit=true;Up=Y.Up;Fw=Y.V;if(Y.Cap.IsValid())Up=Y.Up;}
		// blink: a quick rise and a slow fall, each on its own clock unless something gets them in step
		const float Own=FMath::Fmod(Clock+Y.Phase,Y.Period),Step=FMath::Fmod(Clock,2.1f),t=Sync>.5f?Step:Own;float B=t<.14f?t/.14f:FMath::Exp(-(t-.14f)*3.2f);Y.Flash=FMath::Max(0.f,Y.Flash-Dt*1.4f);B=FMath::Max((Y.St==Landed?.22f:.06f)+B,Y.Flash);if(Hurt>0)B*=.12f;
		const float Light=B*(Y.St==Caged?.75f:1.f);
		const int g=i%3;Grp[g]+=Light;Gp[g]+=Y.P;Gn[g]++;
		// pose
		FVector X=Fw.GetSafeNormal();if(X.IsNearlyZero())X=FVector::ForwardVector;FQuat Rot;
		if(bSit){X=(X-Up*FVector::DotProduct(X,Up)).GetSafeNormal();if(X.IsNearlyZero())X=FVector::CrossProduct(Up,FVector::RightVector).GetSafeNormal();Rot=FRotationMatrix::MakeFromXZ(X,Up).ToQuat();}
		else{X.Z=FMath::Clamp(X.Z,-.5f,.5f);Rot=FRotationMatrix::MakeFromXZ(X.GetSafeNormal(),FVector::UpVector).ToQuat()*FQuat(FVector::RightVector,.38f);} // they fly nose up, lamp hanging
		const FVector S(Body),O(.0001f);const bool Flew=bWings&&!bSit;
		Fly->UpdateInstanceTransform(i,FTransform(Rot,Y.P,Flew?S:O),true,false,false);Rest->UpdateInstanceTransform(i,FTransform(Rot,Y.P,Flew?O:S),true,false,false);
		const float Flap=((Frame+i)&1)?1.35f:-.25f;Wing->UpdateInstanceTransform(i,FTransform(Rot,Y.P,Flew?FVector(Body,Body,Body*Flap):O),true,false,false);
		const float Lum=Light*(Y.St==Landed?16.f:9.f);Fly->SetCustomDataValue(i,0,Lum,false);Rest->SetCustomDataValue(i,0,Lum,false);
	}
	MeanDist=Out?Sum/Out:0;
	// three lamps only, carried by three parts of the flock
	for(int g=0;g<3;g++){const float a=Gn[g]?Grp[g]/Gn[g]:0;const bool On=bOpen||g==0;const FVector At=!bOpen?Belly+FVector(0,0,-20):Gp[g]/FMath::Max(1,Gn[g]);Lamp[g]->SetWorldLocation(FMath::VInterpTo(Lamp[g]->GetComponentLocation(),At,Dt,8));Lamp[g]->SetIntensity(On?(bOpen?350+2400*a:500+2200*a):0);}
	Hum-=Dt;if(Hum<0){Hum=2.8f;if(FVector::Dist(C,Mid)<1800)UGSound(this,"firefly_hum",Mid,bOpen?.4f:.2f);}
	PrevV=Vj;const float Ms=(FPlatformTime::Seconds()-t0)*1000;CostSum+=Ms;CostN++;if(Clock>3)CostWorst=FMath::Max(CostWorst,Ms);
}
FVector AFireflies::Visit()const{for(auto&Y:F)if(Y.St==Landed)return Y.P;return FVector::ZeroVector;}
namespace
{
	AFireflies* FfFirst(const UWorld*W){for(TActorIterator<AFireflies>It(W);It;++It)return *It;return nullptr;}
	// scene setting only: stand the jelly beside one that has settled
	FBotWord W0(TEXT("ff_visit"),[](UWorld*W,const TArray<FString>&){auto*A=FfFirst(W);auto*Jj=Cast<AJelly>(UGameplayStatics::GetPlayerPawn(W,0));if(A&&Jj){const FVector P=A->Visit();if(!P.IsZero()){FHitResult H;FVector To=P+FVector(-260,0,80);if(W->LineTraceSingleByChannel(H,To+FVector(0,0,150),To-FVector(0,0,600),ECC_GameTraceChannel1))To=H.ImpactPoint+FVector(0,0,55);Jj->Place(To);UE_LOG(LogUG,Display,TEXT("fireflies visit %s"),*To.ToCompactString());}}});
	FBotRead R0(TEXT("jar_open"),[](const UWorld*W){auto*A=FfFirst(W);return A?(double)A->bOpen:-1.;});
	FBotRead R1(TEXT("ff_out"),[](const UWorld*W){auto*A=FfFirst(W);return A?(double)A->Out:-1.;});
	FBotRead R2(TEXT("ff_dist"),[](const UWorld*W){auto*A=FfFirst(W);return A?(double)A->MeanDist:-1.;});
	FBotRead R3(TEXT("ff_near"),[](const UWorld*W){auto*A=FfFirst(W);return A&&A->Out==24&&A->MeanDist<900?1.:0.;});
	FBotRead R4(TEXT("ff_settled"),[](const UWorld*W){auto*A=FfFirst(W);return A?(double)A->Settled:-1.;});
	FBotRead R5(TEXT("ff_company"),[](const UWorld*W){auto*A=FfFirst(W);return A?(double)A->Company:-1.;});
	FBotRead R6(TEXT("cork_hit"),[](const UWorld*W){auto*A=FfFirst(W);return A?(double)A->CorkHit:-1.;});
	FBotRead R7(TEXT("ff_ms"),[](const UWorld*W){auto*A=FfFirst(W);return A&&A->CostN?A->CostSum/A->CostN:-1.;});
	FBotRead R8(TEXT("ff_ms_worst"),[](const UWorld*W){auto*A=FfFirst(W);return A?(double)A->CostWorst:-1.;});
}
