#include "Chimes.h"
#include "Jelly.h"
#include "Story.h"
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

// biggest and lowest on the player's left
static const float PotR[5]={56,50,44,39,34},PotH[5]={105,93,83,73,64},PotM[5]={14,11.5f,9.5f,7.5f,6},Rim[5]={55,64,73,82,91};
static const int32 Tune[5]={3,1,4,0,2};
static constexpr float BarZ=345,Gap=170,MaxTilt=1.1345f /*65 degrees*/,Grav=980,PostY=446;
static UStaticMesh* ChMesh(const TCHAR*Dir,const FString&N){return LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("%s/%s.%s"),Dir,*N,*N),nullptr,LOAD_NoWarn|LOAD_Quiet);}
static UStaticMesh* ChToy(const FString&N){return ChMesh(TEXT("/Game/Lanes/toysa"),N);}

AChimes::AChimes(){PrimaryActorTick.bCanEverTick=true;PrimaryActorTick.TickGroup=TG_PrePhysics;RootComponent=CreateDefaultSubobject<USceneComponent>("Root");}
UStaticMeshComponent* AChimes::Part(UStaticMesh*M,const FVector&At,bool bSolid)
{
	auto*C=NewObject<UStaticMeshComponent>(this);C->SetStaticMesh(M);C->SetMobility(EComponentMobility::Movable);C->SetupAttachment(RootComponent);C->SetRelativeLocation(At);C->SetGenerateOverlapEvents(false);
	if(bSolid){C->SetCollisionProfileName("BlockAllDynamic");C->SetCollisionResponseToChannel(ECC_GameTraceChannel1,ECR_Block);C->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);}else C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->RegisterComponent();Keep.Add(C);return C;
}
void AChimes::BeginPlay()
{
	Super::BeginPlay();FloorZ=GetActorLocation().Z;
	Part(ChToy("SM_ToyRod"),FVector::ZeroVector,true);
	Part(ChToy("SM_ToyBatten"),FVector(10,0,BarZ-12),false);
	for(int k=0;k<5;k++){const int p=Tune[k];const FVector At(2,(k-2)*95.f,BarZ-12+16+p*15+17);auto*C=Part(ChToy(FString::Printf(TEXT("SM_ToyPeg%d"),p+1)),At,false);Pegs.Add(C);PegHome.Add(At);Hop.Add(0);}
	UStaticMesh*Twine=ChToy("SM_ToyTwine"),*Nut=ChMesh(TEXT("/Game/Mesh"),"SM_HexNut");
	Pots.SetNum(5);
	for(int i=0;i<5;i++)
	{
		auto&P=Pots[i];P.Pivot=FVector(0,(i-2)*Gap,BarZ);P.R=PotR[i];P.H=PotH[i];P.Mass=PotM[i];P.Lt=BarZ-(Rim[i]+P.H);P.Len=P.Lt+P.H*.55f;
		P.Pot=Part(ChToy(FString::Printf(TEXT("SM_ToyPot%d"),i+1)),P.Pivot,true);P.Twine=Part(Twine,P.Pivot,false);P.Clap=Part(Twine,P.Pivot,false);UStaticMesh*Cm=i==3?ChMesh(TEXT("/Game/Mesh"),"SM_Button"):Nut;P.Nut=Part(Cm,P.Pivot,false);
		if(Cm){const float s=(i==3?34.f:26.f)/FMath::Max(1.f,(float)Cm->GetBounds().BoxExtent.X*2);P.Nut->SetRelativeScale3D(FVector(s));}
		P.Q=FVector2D(FMath::FRandRange(-.02f,.02f),FMath::FRandRange(-.02f,.02f));Place(P);
	}
	Water=NewObject<UInstancedStaticMeshComponent>(this);Water->SetupAttachment(RootComponent);Water->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere")));if(auto*M=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Jelly/M_Water.M_Water")))Water->SetMaterial(0,M);Water->SetCollisionEnabled(ECollisionEnabled::NoCollision);Water->SetCastShadow(false);Water->NumCustomDataFloats=2;Water->RegisterComponent();
}
FQuat AChimes::Tilt(const FPot&P)const{const float a=P.Q.Size();return a>1e-5f?FQuat(FVector(P.Q.Y,-P.Q.X,0)/a,a):FQuat::Identity;}
FVector AChimes::BobAt(int32 I)const{const auto&P=Pots[I];return GetActorTransform().TransformPosition(P.Pivot+Tilt(P).RotateVector(FVector(0,0,-P.Len+P.Z)));}
FVector AChimes::BobVel(const FPot&P)const{const float c=FMath::Cos(FMath::Min(1.5f,(float)P.Q.Size()));return GetActorTransform().TransformVector(FVector(P.W.X*P.Len*c,P.W.Y*P.Len*c,P.ZV));}
void AChimes::Push(FPot&P,const FVector&Dv){const FVector d=GetActorTransform().InverseTransformVector(Dv);P.W+=FVector2D(d.X,d.Y)/P.Len;if(d.Z>0)P.ZV=FMath::Min(260.f,P.ZV+(float)d.Z*.6f);P.W=P.W.GetSafeNormal()*FMath::Min(4.2f,(float)P.W.Size());P.YawV+=FMath::FRandRange(-1.f,1.f)*FMath::Min(3.f,(float)Dv.Size()/150);}
void AChimes::Place(FPot&P)
{
	const FQuat T=Tilt(P),Tw=T*FQuat(FVector::UpVector,P.Yaw);const FVector Top=P.Pivot+T.RotateVector(FVector(0,0,-P.Lt+P.Z));
	const FVector Down=(Top-P.Pivot);const float L=Down.Size();P.Twine->SetRelativeLocationAndRotation(P.Pivot,T);P.Twine->SetRelativeScale3D(FVector(1,1,L/100));
	P.Pot->SetRelativeLocationAndRotation(Top,Tw);
	// the clapper hangs from inside the crown and lags behind
	const FVector In=Top+Tw.RotateVector(FVector(0,0,-8));const float a=P.C.Size();const FQuat Cq=a>1e-5f?FQuat(FVector(P.C.Y,-P.C.X,0)/a,a):FQuat::Identity;const float Cl=P.H+8;
	P.Clap->SetRelativeLocationAndRotation(In,Cq);P.Clap->SetRelativeScale3D(FVector(.6f,.6f,Cl/100));P.Nut->SetRelativeLocationAndRotation(In+Cq.RotateVector(FVector(0,0,-Cl)),Cq*FQuat(FVector::ForwardVector,1.2f));
}
FVector AChimes::SurfaceVelocity(const FVector&At)const
{
	float Best=1e9;FVector V=FVector::ZeroVector;for(int i=0;i<Pots.Num();i++){const float d=FVector::DistSquared(At,BobAt(i));if(d<Best){Best=d;V=BobVel(Pots[i]);}}return V.GetClampedToMaxSize(500);
}
void AChimes::Load(const FVector&At,const FVector&I,float Dt)
{
	// only a jelly that is holding on (honey, or gripping) drags a pot with its weight; bumps are handled by contact below
	if(!J.IsValid()||J->Body.Anchored<6)return;int B=-1;float Best=1e9;for(int i=0;i<Pots.Num();i++){const float d=FVector::DistSquared(At,BobAt(i));if(d<Best){Best=d;B=i;}}if(B<0)return;auto&P=Pots[B];Hung++;
	const FVector L=GetActorTransform().InverseTransformVector(I);FVector2D Dw=FVector2D(L.X,L.Y)/((P.Mass+25*FMath::Cube(J->Size))*P.Len);P.W+=Dw.GetSafeNormal()*FMath::Min(.06f,(float)Dw.Size());bQuiet=false;
}
void AChimes::Ring(int32 I,float Speed,bool bPlayed)
{
	auto&P=Pots[I];if(Clock-P.LastRing<.22f)return;P.LastRing=Clock;const FVector At=BobAt(I);const float Vol=FMath::Clamp(Speed/420.f,.16f,1.f);const FString N=FString::Printf(TEXT("chime_%d"),I+1);
	UGSound(this,N,At,Vol,1);const bool Frost=J.IsValid()&&J->Essence==EEssence::Frost;if(bPlayed&&Frost)UGSound(this,N,At,Vol*.5f,2.f); // rigid ice rings an octave on top
	P.CW+=FVector2D(FMath::FRandRange(-1.f,1.f),FMath::FRandRange(-1.f,1.f))*FMath::Min(5.f,Speed/80);
	if(Speed>150)if(auto*G=AGoo::Get(GetWorld()))G->Dust(At+FVector(0,0,P.H*.5f),FVector::UpVector,FMath::Min(260.f,Speed*.5f),FMath::Clamp((int)(Speed/60),2,9),14,FLinearColor(.55f,.36f,.22f));
	if(bPlayed&&J.IsValid()&&J->Essence==EEssence::Glow)Foxfire(P);
	if(bPlayed&&Speed>230)Drip(I);
	if(bPlayed&&Speed>45&&Clock-P.LastCount>.6f){P.LastCount=Clock;Note(I);}
}
void AChimes::Foxfire(FPot&P)
{
	// a glowing jelly leaves a little of its light inside the pot, and it takes a long while to go out
	if(!P.Light){P.Light=NewObject<UPointLightComponent>(this);P.Light->SetupAttachment(P.Pot);P.Light->SetRelativeLocation(FVector(0,0,-P.H*.8f));P.Light->SetAttenuationRadius(300);P.Light->SetLightColor(FLinearColor(.2f,1.f,.6f));P.Light->SetCastShadows(false);P.Light->RegisterComponent();}
	P.Glow=1;
}
void AChimes::Drip(int32 I)
{
	// every pot holds one drop from the last rain; a good knock shakes it out, and then it is ordinary dew
	auto&P=Pots[I];if(!P.bWet)return;P.bWet=false;const FTransform T=GetActorTransform();FDrop d;d.P=BobAt(I)+FVector(0,0,-P.H*.55f);d.V=BobVel(P)*.5f;d.R=13;d.Wait=0;d.Live=true;
	Drops.Add(d);Water->AddInstance(FTransform(FQuat::Identity,d.P,FVector(d.R/50)),true);
}
void AChimes::Struck(const FVector&At,const FVector&V,float S,bool F)
{
	// the rod itself: a knock at a foot sets all five muttering
	const FVector L=GetActorTransform().InverseTransformPosition(At);if(FMath::Abs(L.Y)<400||S<90)return;
	for(int i=0;i<5;i++){auto&P=Pots[i];P.W+=FVector2D(FMath::FRandRange(-1.f,1.f),FMath::FRandRange(-1.f,1.f))*FMath::Min(1.3f,S/600);Ring(i,S*FMath::FRandRange(.1f,.22f),false);}
}
void AChimes::Note(int32 I)
{
	LastNote=I+1;Count[I]++;
	if(Hist.Num()&&Hist.Last().P==I)Hist.Last().T=Clock;else Hist.Add({I,Clock});if(Hist.Num()>5)Hist.RemoveAt(0);
	Progress=0;for(int k=Hist.Num();k>0;k--){const int s=Hist.Num()-k;bool Ok=Clock-Hist[s].T<=20;for(int i=0;i<k&&Ok;i++)Ok=Hist[s+i].P==Tune[i];if(Ok){Progress=k;break;}}
	UE_LOG(LogUG,Display,TEXT("chime %d played, tune %d/5, t=%.1f"),I+1,Progress,Clock);
	// the pegs that match so far nod and shed a pinch of pollen: the lath is keeping count
	for(int k=0;k<Progress;k++){Hop[k]=FMath::Max(Hop[k],k==Progress-1?1.f:.45f);}
	if(Progress>0)if(auto*G=AGoo::Get(GetWorld()))G->Dust(Pegs[Progress-1]->GetComponentLocation()-FVector(8,0,0),FVector(-1,0,.4f),90,3+Progress*2,9,FLinearColor(.95f,.72f,.18f));
	if(Progress==5&&!bSolved)Solve();
}
void AChimes::Solve()
{
	bSolved=true;Progress=5;SongT=1.0f;SongAt=0;UE_LOG(LogUG,Display,TEXT("chimes solved at t=%.1f"),Clock);
	int n=0;for(TActorIterator<AFlower>It(GetWorld());It;++It)if(It->OpenTo<.5f&&FVector::Dist(It->GetActorLocation(),GetActorLocation())<760){It->OpenTo=1;UGSound(this,"bloom",It->GetActorLocation(),.9f);n++;}
	UE_LOG(LogUG,Display,TEXT("chimes: %d blooms opening"),n);
	const FTransform T=GetActorTransform();
	for(int i=0;i<12;i++){FDrop d;d.P=T.TransformPosition(FVector(FMath::FRandRange(-5.f,30.f),(i-5.5f)*68+FMath::FRandRange(-20.f,20.f),BarZ+110+FMath::FRandRange(0.f,90.f)));d.V=T.TransformVector(FVector(FMath::FRandRange(-190.f,30.f),FMath::FRandRange(-60.f,60.f),FMath::FRandRange(0.f,160.f)));d.R=FMath::FRandRange(11.f,16.f);d.Wait=.3f+i*.09f;d.Live=true;Drops.Add(d);Water->AddInstance(FTransform(FQuat::Identity,d.P,FVector(.0001f)),true);}
}
void AChimes::Shower(float Dt)
{
	bool Any=false;FCollisionQueryParams Q(SCENE_QUERY_STAT(ChimeDew),false,this);if(J.IsValid())Q.AddIgnoredActor(J.Get());
	for(int i=0;i<Drops.Num();i++){auto&d=Drops[i];if(!d.Live)continue;Any=true;if(d.Wait>0){d.Wait-=Dt;continue;}
		d.V.Z-=700*Dt;const FVector Nx=d.P+d.V*Dt;FHitResult H;FVector S(d.R/50);
		if(GetWorld()->LineTraceSingleByChannel(H,d.P,Nx,ECC_GameTraceChannel1,Q)||Nx.Z<FloorZ-600)
		{
			d.Live=false;const FVector At=H.bBlockingHit?H.ImpactPoint+H.ImpactNormal*d.R:Nx;
			auto*D=GetWorld()->SpawnActorDeferred<ADew>(ADew::StaticClass(),FTransform::Identity);if(D){D->Drops.Add(FVector4(At.X,At.Y,At.Z,d.R));UGameplayStatics::FinishSpawningActor(D,FTransform::Identity);} // from here it is ordinary dew
			if(auto*G=AGoo::Get(GetWorld()))G->Burst(At,FVector::UpVector,110,3,.3f,1.f,FVector::ZeroVector);UGSound(this,"dew_1",At,.35f,1.4f);S=FVector(.0001f);
		}
		else{d.P=Nx;const float st=FMath::Clamp(d.V.Size()/700,0.f,.6f);S*=FVector(1-st*.3f,1-st*.3f,1+st);}
		Water->UpdateInstanceTransform(i,FTransform(FQuat::Identity,d.P,S),true,false,false);Water->SetCustomDataValue(i,0,d.R,false);Water->SetCustomDataValue(i,1,0,false);
	}
	if(!Any){Drops.Reset();Water->ClearInstances();}
}
void AChimes::Tick(float Dt)
{
	Super::Tick(Dt);if(!J.IsValid()){J=Cast<AJelly>(UGameplayStatics::GetPlayerPawn(this,0));return;}
	const double t0=FPlatformTime::Seconds();Dt=FMath::Min(Dt,.033f);Clock+=Dt;const FVector C=J->Com(),Mid=GetActorLocation()+FVector(0,0,150);const float Far=FVector::Dist(C,Mid);
	if(Far>4500&&!Drops.Num()&&SongT<0){CostSum+=(FPlatformTime::Seconds()-t0)*1000;CostN++;return;}
	const float JR=50*J->Size,Mj=25*FMath::Cube(J->Size);const FTransform X=GetActorTransform();
	// swing
	for(int i=0;i<5;i++){auto&P=Pots[i];
		for(int s=0;s<4;s++){const float h=Dt/4;const float a=P.Q.Size();FVector2D Acc=a>1e-5f?P.Q/a*(-(Grav/P.Len)*FMath::Sin(a)):FVector2D::ZeroVector;Acc-=P.W*.42f;
			Acc+=FVector2D(FMath::Sin(Clock*.83f+i*1.7f),.6f*FMath::Sin(Clock*1.13f+i*2.9f))*.05f; // the draught through the broken pane
			P.W+=Acc*h;P.Q+=P.W*h;const float b=P.Q.Size();if(b>MaxTilt){const FVector2D u=P.Q/b;P.Q=u*MaxTilt;const float o=FVector2D::DotProduct(P.W,u);if(o>0)P.W-=u*o*1.3f;}
			const float Ymax=PostY-P.R,y=P.Pivot.Y+P.Len*FMath::Sin(P.Q.Y);if(FMath::Abs(y)>Ymax){P.Q.Y=FMath::Asin(FMath::Clamp((FMath::Sign(y)*Ymax-P.Pivot.Y)/P.Len,-1.f,1.f));if(P.W.Y*y>0){const float v=FMath::Abs(P.W.Y)*P.Len;P.W.Y*=-.35f;if(v>60)Ring(i,v*.6f,false);}}
			P.ZV+=(-260*P.Z-7*P.ZV)*h;P.Z+=P.ZV*h;P.Z=FMath::Clamp(P.Z,-12.f,34.f);
			P.CW+=(-P.C*(Grav/(P.H+8))-P.CW*2.2f-Acc*.8f)*h;P.C+=P.CW*h;P.C=P.C.GetSafeNormal()*FMath::Min(.5f,(float)P.C.Size());}
		P.Yaw+=P.YawV*Dt;P.YawV+=(-P.Yaw*5-P.YawV*.9f)*Dt;
		if(!FMath::IsFinite(P.Q.X+P.Q.Y+P.W.X+P.W.Y+P.Z)){BadNum++;P.Q=P.W=FVector2D::ZeroVector;P.Z=P.ZV=0;}
		MaxAngle=FMath::Max(MaxAngle,(float)FMath::RadiansToDegrees(P.Q.Size()));
	}
	// the jelly: a mass meeting a pot. A small drop barely stirs it, a melon sends it flying to the stop
	if(Far<900+JR)for(int i=0;i<5;i++){auto&P=Pots[i];const FVector B=BobAt(i);const float hh=P.H*.45f,dz=C.Z-B.Z;const FVector Near(B.X,B.Y,B.Z+FMath::Clamp(dz,-hh,hh));const float d=FVector::Dist(C,Near);const float Pen=JR*.98f+P.R*.9f+4-d;
		if(Pen>0){const FVector n=(Near-C).GetSafeNormal();const FVector Vj=J->Vel();const float vr=FVector::DotProduct(Vj-BobVel(P),n);const float k=FMath::Min(1.3f,1.5f*Mj/(Mj+P.Mass));
			if(vr>0)Push(P,n*vr*k);const FVector Ln=X.InverseTransformVector(n);P.Q+=FVector2D(Ln.X,Ln.Y)*(FMath::Min(Pen,30.f)*FMath::Min(1.f,k)*Dt*9/P.Len);
			const float Hit=FMath::Max3(vr,(float)FVector::DotProduct(Vj,n),0.f);if(!P.bTouch&&Hit>45){P.bTouch=true;Ring(i,Hit,true);}else if(!P.bTouch&&Hit>12){P.bTouch=true;Ring(i,Hit,false);}}
		else if(Pen<-14)P.bTouch=false;}
	// anything thrown or rolled into them: marbles, corks, buttons fired out of the gel
	if(Far<3200){TArray<FOverlapResult> Ov;FCollisionObjectQueryParams O(ECC_PhysicsBody);GetWorld()->OverlapMultiByObjectType(Ov,Mid,FQuat::Identity,O,FCollisionShape::MakeSphere(620));
		for(auto&o:Ov){auto*Co=o.GetComponent();if(!Co||!Co->IsSimulatingPhysics()||!Co->RigidBodyIsAwake())continue;const FVector At=Co->Bounds.Origin,V=Co->GetPhysicsLinearVelocity();const float Ro=Co->Bounds.SphereRadius*.7f;
			for(int i=0;i<5;i++){auto&P=Pots[i];const FVector B=BobAt(i);const float hh=P.H*.45f;const FVector Near(B.X,B.Y,B.Z+FMath::Clamp((float)(At.Z-B.Z),-hh,hh));if(FVector::Dist(At,Near)>Ro+P.R+14)continue;const FVector n=(Near-At).GetSafeNormal();const float vr=FVector::DotProduct(V-BobVel(P),n);if(vr<40)continue;const float m=Co->GetMass();Push(P,n*vr*FMath::Min(1.4f,1.7f*m/(m+P.Mass)));Ring(i,vr,V.Size()>80);}}}
	// pot on pot
	for(int i=0;i<5;i++)for(int k=i+1;k<5;k++){auto&A=Pots[i];auto&B=Pots[k];const FVector a=BobAt(i),b=BobAt(k);const float d=FVector::Dist(a,b),Min=A.R+B.R;if(d>=Min)continue;const FVector n=(b-a).GetSafeNormal();const float vr=FVector::DotProduct(BobVel(A)-BobVel(B),n);const FVector Ln=X.InverseTransformVector(n)*(Min-d)*.5f;A.Q-=FVector2D(Ln.X,Ln.Y)/A.Len;B.Q+=FVector2D(Ln.X,Ln.Y)/B.Len;if(vr>0){const float Jn=1.7f*vr/(1/A.Mass+1/B.Mass);Push(A,-n*Jn/A.Mass);Push(B,n*Jn/B.Mass);if(vr>35){Ring(i,vr,false);Ring(k,vr,false);}}}
	for(auto&P:Pots){const float b=P.Q.Size();if(b>MaxTilt)P.Q*=MaxTilt/b;Place(P);if(P.Light){P.Glow=FMath::Max(0.f,P.Glow-Dt/14);P.Light->SetIntensity(2600*P.Glow);P.Light->SetVisibility(P.Glow>0);}}
	for(int k=0;k<5;k++){Hop[k]=FMath::Max(0.f,Hop[k]-Dt*(bSolved?.35f:1.1f));const float h=Hop[k];Pegs[k]->SetRelativeLocation(PegHome[k]+FVector(-10*h,0,9*FMath::Abs(FMath::Sin(h*9))*h));}
	// a breath of wind now and then: something sways and clinks, so the eye finds it
	Breeze-=Dt;if(Breeze<0){Breeze=bSolved?1.4f:FMath::FRandRange(3.5f,8.f);const int i=bSolved?Tune[BreezeAt++%5]:FMath::RandHelper(5); // once it has been played to them the draught keeps the tune
		Pots[i].W+=FVector2D(FMath::FRandRange(.15f,.3f),FMath::FRandRange(-.2f,.2f));if(Far<2600&&!Pots[i].bTouch)UGSound(this,FString::Printf(TEXT("chime_%d"),i+1),BobAt(i),.09f);}
	// the chimes sing their own tune back
	if(SongT>=0){SongT-=Dt;if(SongT<0){const int i=Tune[SongAt];Ring(i,300,false);Pots[i].W+=FVector2D(.7f,0);Hop[SongAt]=1;if(++SongAt<5)SongT=.34f;}}
	if(Drops.Num())Shower(Dt);
	const float Ms=(FPlatformTime::Seconds()-t0)*1000;CostSum+=Ms;CostN++;if(Clock>3)CostWorst=FMath::Max(CostWorst,Ms);
}
namespace
{
	AChimes* ChFirst(const UWorld*W){for(TActorIterator<AChimes>It(W);It;++It)return *It;return nullptr;}
	FBotRead R0(TEXT("chime"),[](const UWorld*W){auto*C=ChFirst(W);return C?(double)C->LastNote:-1.;});
	FBotRead R1(TEXT("chime1"),[](const UWorld*W){auto*C=ChFirst(W);return C?(double)C->Count[0]:-1.;});
	FBotRead R2(TEXT("chime2"),[](const UWorld*W){auto*C=ChFirst(W);return C?(double)C->Count[1]:-1.;});
	FBotRead R3(TEXT("chime3"),[](const UWorld*W){auto*C=ChFirst(W);return C?(double)C->Count[2]:-1.;});
	FBotRead R4(TEXT("chime4"),[](const UWorld*W){auto*C=ChFirst(W);return C?(double)C->Count[3]:-1.;});
	FBotRead R5(TEXT("chime5"),[](const UWorld*W){auto*C=ChFirst(W);return C?(double)C->Count[4]:-1.;});
	FBotRead R12(TEXT("gift_dew"),[](const UWorld*W){auto*S=AStory::Get(W);int n=0;for(TActorIterator<ADew>It(W);It;++It)if(!S||*It!=S->Dew)n+=It->Taken;return (double)n;});
	FBotRead R13(TEXT("chime_hung"),[](const UWorld*W){auto*C=ChFirst(W);return C?(double)C->Hung:-1.;});
	FBotRead R6(TEXT("chimes_solved"),[](const UWorld*W){auto*C=ChFirst(W);return C?(double)C->bSolved:-1.;});
	FBotRead R7(TEXT("chime_prog"),[](const UWorld*W){auto*C=ChFirst(W);return C?(double)C->Progress:-1.;});
	FBotRead R8(TEXT("chime_maxang"),[](const UWorld*W){auto*C=ChFirst(W);return C?(double)C->MaxAngle:-1.;});
	FBotRead R9(TEXT("chime_nan"),[](const UWorld*W){auto*C=ChFirst(W);return C?(double)C->BadNum:-1.;});
	FBotRead R10(TEXT("chime_ms"),[](const UWorld*W){auto*C=ChFirst(W);return C&&C->CostN?C->CostSum/C->CostN:-1.;});
	FBotRead R11(TEXT("chime_ms_worst"),[](const UWorld*W){auto*C=ChFirst(W);return C?(double)C->CostWorst:-1.;});
}
