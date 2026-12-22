#include "Small.h"
#include "Story.h"
#include "Goo.h"
#include "Wet.h"
#include "Sound_.h"
#include "Underglass.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
namespace Sml
{
	float RR(float a,float b){return FMath::FRandRange(a,b);}
	AJelly*Jel(const UObject*O){return Cast<AJelly>(UGameplayStatics::GetPlayerPawn(O,0));}
	UStaticMesh*Ms(const FString&N){return LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Mesh/%s.%s"),*N,*N));}
	FQuat Eul(const TArray<TSharedPtr<FJsonValue>>&R){const FQuat x(FVector::ForwardVector,FMath::DegreesToRadians(R[0]->AsNumber())),y(FVector::RightVector,FMath::DegreesToRadians(R[1]->AsNumber())),z(FVector::UpVector,FMath::DegreesToRadians(R[2]->AsNumber()));const FQuat q=z*y*x;return FQuat(-q.X,q.Y,-q.Z,q.W);}
	FVector Pos(const TArray<TSharedPtr<FJsonValue>>&P){return FVector(P[0]->AsNumber(),-P[1]->AsNumber(),P[2]->AsNumber())*100;}
	TSharedPtr<FJsonObject> Js(const TCHAR*N){FString S;TSharedPtr<FJsonObject> O;if(!FFileHelper::LoadFileToString(S,*(FPaths::ProjectContentDir()/TEXT("Data")/N))){UE_LOG(LogUG,Error,TEXT("no %s"),N);return O;}auto Rd=TJsonReaderFactory<>::Create(S);FJsonSerializer::Deserialize(Rd,O);return O;}
	UInstancedStaticMeshComponent*Ism(AActor*A,UStaticMesh*M,UMaterialInterface*Mt,bool Shadow){auto*I=NewObject<UInstancedStaticMeshComponent>(A);I->SetStaticMesh(M);if(Mt)I->SetMaterial(0,Mt);I->SetCollisionEnabled(ECollisionEnabled::NoCollision);I->SetMobility(EComponentMobility::Movable);I->SetGenerateOverlapEvents(false);I->SetCastShadow(Shadow);I->SetupAttachment(A->GetRootComponent());I->SetUsingAbsoluteLocation(true);I->SetUsingAbsoluteRotation(true);I->SetUsingAbsoluteScale(true);I->RegisterComponent();return I;}
	void Say(const UWorld*W,const char*Id,const TCHAR*T){if(auto*S=AStory::Get(W))S->Note(Id,T);}
	FVector Wind(const FVector&P,float t){return FVector(FMath::Sin(t*.31f+P.Y*.0011f)+.5f*FMath::Sin(t*.83f+P.Z*.004f),FMath::Cos(t*.23f+P.X*.0013f)+.5f*FMath::Sin(t*.61f+P.X*.003f),.35f*FMath::Sin(t*.47f+P.X*.002f+P.Y*.0017f))*34;}
	const FTransform Hid(FQuat::Identity,FVector(0,0,-90000),FVector(.0001f));
}
using namespace Sml;
// ---- springy plants
APlant::APlant(){PrimaryActorTick.bCanEverTick=true;Mesh=CreateDefaultSubobject<UStaticMeshComponent>("Mesh");RootComponent=Mesh;Mesh->SetMobility(EComponentMobility::Movable);Mesh->SetGenerateOverlapEvents(false);Mesh->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);}
void APlant::BeginPlay()
{
	Super::BeginPlay();Mesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);HomeR=GetActorQuat();if(Mesh->GetStaticMesh())High=FMath::Max(60.f,(float)Mesh->GetStaticMesh()->GetBounds().BoxExtent.Z*2*(float)GetActorScale3D().Z);
	if(Kind=="pod"){for(int s=0;s<2;s++){auto*C=NewObject<UStaticMeshComponent>(this);C->SetStaticMesh(Ms(s?TEXT("SM_SeedPod_R"):TEXT("SM_SeedPod_L")));C->SetMobility(EComponentMobility::Movable);C->SetGenerateOverlapEvents(false);C->SetCollisionEnabled(ECollisionEnabled::QueryOnly);C->SetupAttachment(Mesh);C->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);C->RegisterComponent();Valves.Add(C);}Seeds=Ism(this,Ms(TEXT("SM_BalsamSeed")),nullptr,true);TArray<FTransform> A;A.Init(Hid,9);Seeds->AddInstances(A,false,true);Fly.SetNum(9);}
}
FVector APlant::SurfaceVelocity(const FVector&P)const{const float h=FMath::Clamp((P.Z-GetActorLocation().Z),0.0,(double)High);return FVector(LV.X,LV.Y,0)*h;}
void APlant::Load(const FVector&P,const FVector&I,float Dt){const float h=FMath::Clamp((P.Z-GetActorLocation().Z)/High,0.0,1.0);LF+=FVector2D(I.X,I.Y)*h*.0011f;}
void APlant::Struck(const FVector&P,const FVector&V,float Sp,bool F)
{
	const float h=FMath::Clamp((P.Z-GetActorLocation().Z)/High,.15,1.0);LV+=FVector2D(V.X,V.Y)*h*.0016f;if(Sp>90)UGSound(this,"leaf_brush",P,FMath::Clamp(Sp/900,.15f,.8f));auto*j=Jel(this);auto*G=AGoo::Get(GetWorld());
	if(Kind=="mint"&&Sp>150&&j){Say(GetWorld(),"mint",TEXT("Mmm, squashed mint. That's freezing!"));if(G)G->Dust(P,FVector::UpVector,300,16,34,FLinearColor(.45f,.62f,.50f));if(j->Essence==EEssence::None&&Cool<=0&&Sp>640){Cool=8;j->Essence=EEssence::Frost;j->EssenceTime=16;UGSound(this,"essence_frost",P,.8f);}}
	if(Kind=="pod"&&Open<=0&&Cool<=0&&j){Open=.001f;OpenV=26;Cool=34;UGSound(this,"cork_pop",P,1);const FVector Top=GetActorLocation()+GetActorQuat().RotateVector(FVector(0,0,160*GetActorScale3D().Z));for(auto&s:Fly){s.On=true;s.P=Top+FMath::VRand()*18;s.V=(FVector(RR(-1,1),RR(-1,1),RR(.5f,1.5f))).GetSafeNormal()*RR(600,1150);}const FVector d=(j->Com()-Top).GetSafeNormal();j->Kick(d*520+FVector(0,0,300));if(G)G->Dust(Top,FVector::UpVector,500,14,26,FLinearColor(.5f,.6f,.3f));if(auto*Li=ALitter::Get(GetWorld()))Li->Gust(Top,420,300);Say(GetWorld(),"pod",TEXT("It popped! Are there any more? I want to do that again."));}
	if(Kind=="berry"&&Sp>260){if(G)G->Dust(P,-V.GetSafeNormal(),260,6,16,FLinearColor(.6f,.05f,.05f));if(auto*W=AWet::Get(GetWorld()))W->Add(P,70,.5f);Say(GetWorld(),"berry",TEXT("A strawberry as big as me! Somebody's already had a nibble."));}
}
void APlant::Tick(float Dt)
{
	Super::Tick(Dt);Dt=FMath::Min(Dt,.033f);T+=Dt;Cool-=Dt;const FVector W=Wind(GetActorLocation(),GetWorld()->GetTimeSeconds());LV+=(-L*62-LV*3.1f+LF/FMath::Max(Dt,.001f)*.9f+FVector2D(W.X,W.Y)*.0045f)*Dt;LF=FVector2D::ZeroVector;L+=LV*Dt;const float m=L.Size();if(m>.62f){L*=.62f/m;LV*=.4f;}
	const FQuat Lean=FQuat(FVector(-L.Y,L.X,0).GetSafeNormal(),L.Size())*HomeR;if(GetActorQuat().AngularDistance(Lean)>.0008f||!UGOutOfReach(this,GetActorLocation()))SetActorRotation(Lean);
	if(Kind=="pod")
	{
		if(Cool>4&&Open>0){OpenV+=((2.05f-Open)*420-OpenV*7)*Dt;Open+=OpenV*Dt;}else if(Open>0){Open=FMath::Max(0.f,Open-Dt*.6f);}if(Valves.Num()>1){Valves[0]->SetRelativeRotation(FQuat(FVector(-1,0,0),-Open));Valves[1]->SetRelativeRotation(FQuat(FVector(-1,0,0),Open));}
		for(int i=0;i<Fly.Num();i++){auto&s=Fly[i];if(!s.On)continue;s.V.Z-=980*Dt;const FVector n=s.P+s.V*Dt;FHitResult H;if(GetWorld()->LineTraceSingleByChannel(H,s.P,n,ECC_GameTraceChannel1)){s.P=H.ImpactPoint+H.ImpactNormal*6;s.V=s.V.MirrorByVector(H.ImpactNormal)*.42f;if(s.V.Size()<70)s.On=false;}else s.P=n;Seeds->UpdateInstanceTransform(i,FTransform(s.V.ToOrientationQuat(),s.P,FVector(1.1f)),true,false,true);}
	}
}
// ---- dandelion
void ASeedClock::BeginPlay()
{
	Super::BeginPlay();auto O=Js(TEXT("dandelion.json"));if(!O)return;const TCHAR*Nm[]={TEXT("SM_DandelionSeed"),TEXT("SM_DandelionSeed_B"),TEXT("SM_DandelionSeed_C")};TArray<FTransform> T3[3];const FTransform Me=GetActorTransform();
	for(auto&v:O->GetArrayField(TEXT("seeds"))){auto o=v->AsObject();const FString M=o->GetStringField(TEXT("mesh"));FS s;s.K=M.EndsWith("_B")?1:M.EndsWith("_C")?2:0;s.S=o->GetNumberField(TEXT("scale"));s.Rel=FTransform(Eul(o->GetArrayField(TEXT("rot_euler_deg_xyz"))),Pos(o->GetArrayField(TEXT("pos_m"))),FVector(s.S));s.St=0;s.V=FVector::ZeroVector;s.T=0;s.Ph=RR(0,6.28f);const FTransform W=s.Rel*Me;s.P=W.GetLocation();s.Q=W.GetRotation();s.I=T3[s.K].Num();T3[s.K].Add(W);S_.Add(s);}
	for(int k=0;k<3;k++){auto*I=Ism(this,Ms(Nm[k]),nullptr,true);I->AddInstances(T3[k],false,true);Isms.Add(I);}
}
void ASeedClock::Free(FS&s,const FVector&V){if(s.St)return;s.St=1;s.V=V;s.T=0;Gone++;if(Gone%14==1)UGSound(this,"puff",s.P,.8f);if(Gone==30)Say(GetWorld(),"clock",TEXT("Dandelion! I wished for a really big splash."));}
void ASeedClock::Struck(const FVector&P,const FVector&V,float Sp,bool F){Super::Struck(P,V,Sp,F);if(Sp>120){int n=FMath::Clamp(int(Sp/9),6,130);for(auto&s:S_)if(s.St==0&&RR(0,130)<n)Free(s,V*.22f+FMath::VRand()*60+FVector(0,0,90));}}
void ASeedClock::Tick(float Dt)
{
	Super::Tick(Dt);Dt=FMath::Min(Dt,.033f);auto*j=Jel(this);if(!j||!S_.Num())return;if(!bBound){bBound=true;j->OnEvent.AddWeakLambda(this,[this](const FJellyEvent&E){if(E.Kind==FJellyEvent::Splat&&E.Power>420&&FVector::Dist(E.P,GetActorLocation())<700)for(auto&s:S_)if(RR(0,1)<E.Power*.00022f)Free(s,(s.P-E.P).GetSafeNormal()*120+FVector(0,0,120));});}
	const FTransform Me=GetActorTransform();const FVector C=j->Com(),V=j->Vel();const float R=50*j->Size,Sp=V.Size(),t=GetWorld()->GetTimeSeconds();const bool Shaken=LV.Size()>1.9f,Out=!Shaken&&UGOutOfReach(this,Me.GetLocation());
	for(auto&s:S_)
	{
		if(s.St==2)
		{	// at rest until the jelly brushes past
			if((GFrameCounter+s.I)%4==0&&Sp>150&&FVector::DistSquared(C,s.P)<FMath::Square(R+130)){s.St=1;s.V=V*.35f+FVector(0,0,150);s.T=0;}continue;
		}
		if(s.St==0){const FTransform W=s.Rel*Me;if(Out&&FVector::DistSquared(W.GetLocation(),s.P)<.25f)continue;s.P=W.GetLocation();s.Q=W.GetRotation();const FVector Hd=s.P+s.Q.GetUpVector()*70;if(FVector::DistSquared(C,Hd)<FMath::Square(R+45)&&Sp>60)Free(s,V*.3f+(Hd-C).GetSafeNormal()*110+FVector(0,0,70));else if(Shaken&&RR(0,1)<.02f)Free(s,FVector(LV.X,LV.Y,.6f)*60);if(L.Size()<.002f&&LV.Size()<.01f)continue;}
		if(s.St==1)
		{
			s.T+=Dt;const float Away=FVector::Dist(C,s.P);FVector Air=Wind(s.P,t)*1.5f+FVector(0,0,-46+26*FMath::Sin(t*.7f+s.Ph));if(Away<R+260)Air+=V*.75f*(1-Away/(R+260))+(s.P-C).GetSafeNormal()*Sp*.10f;s.V+=(Air-s.V)*(1-FMath::Exp(-2.6f*Dt));const FVector n=s.P+s.V*Dt;
			FHitResult H;if(GetWorld()->LineTraceSingleByChannel(H,s.P+FVector(0,0,4),n,ECC_GameTraceChannel1)){s.P=H.ImpactPoint+H.ImpactNormal*2;if(H.ImpactNormal.Z>.5f&&s.T>.7f){s.St=2;s.Q=(FQuat(FVector(FMath::Cos(s.Ph),FMath::Sin(s.Ph),0),RR(.25f,.9f))*FQuat(FVector::UpVector,s.Ph));}else s.V=s.V.MirrorByVector(H.ImpactNormal)*.4f+H.ImpactNormal*20;}else s.P=n;if(s.P.Z<-3300)s.St=2;
			if(s.St==1){const FVector UpD=(FVector(0,0,190)+(s.V-Air)*-.6f+FVector(FMath::Sin(t*2.1f+s.Ph),FMath::Cos(t*1.7f+s.Ph),0)*38).GetSafeNormal();s.Q=FQuat::Slerp(s.Q,FRotationMatrix::MakeFromZX(UpD,FVector(FMath::Cos(s.Ph+t*.5f),FMath::Sin(s.Ph+t*.5f),0)).ToQuat(),1-FMath::Exp(-3.5f*Dt));}
		}
		Isms[s.K]->UpdateInstanceTransform(s.I,FTransform(s.Q,s.P,FVector(s.S*GetActorScale3D().X)),true,false,true);
	}
}
// ---- web
AWeb::AWeb(){PrimaryActorTick.bCanEverTick=true;RootComponent=CreateDefaultSubobject<USceneComponent>("Root");RootComponent->SetMobility(EComponentMobility::Movable);}
void AWeb::BeginPlay()
{
	Super::BeginPlay();FRandomStream Q(GetUniqueID()*0+int(GetActorLocation().X*7+GetActorLocation().Y));const FTransform M=GetActorTransform();auto Add=[&](FVector2D p,bool pin){X.Add(M.TransformPosition(FVector(0,p.X,p.Y)));Pin.Add(pin);return X.Num()-1;};
	Add(FVector2D(Q.FRandRange(-12,12),Q.FRandRange(4,26)),false);const FVector2D H(0,14);TArray<float> An,Ou;for(int i=0;i<Spokes;i++){An.Add((i+Q.FRandRange(-.22f,.22f))*6.2832f/Spokes);Ou.Add(Radius*Q.FRandRange(.86f,1.12f));}
	for(int r=1;r<=Rings;r++)for(int i=0;i<Spokes;i++){const float f=r==1?.07f:FMath::Pow((r-.4f)/(Rings-.4f),.92f);const float rr=Ou[i]*f*(r==Rings?1:Q.FRandRange(.985f,1.015f));Add(H+FVector2D(FMath::Cos(An[i]),FMath::Sin(An[i]))*rr,r==Rings&&(i%3==0||i%5==0));}
	auto Id=[&](int r,int i){return r==0?0:1+(r-1)*Spokes+(i+Spokes)%Spokes;};auto Cn=[&](int a,int b,float k,float sl){C.Add({a,b,(float)FVector::Dist(X[a],X[b])*sl,k,false});};
	for(int i=0;i<Spokes;i++)for(int r=1;r<=Rings;r++)Cn(Id(r-1,i),Id(r,i),1.f,.985f);for(int r=1;r<=Rings;r++)if(r!=2)for(int i=0;i<Spokes;i++)Cn(Id(r,i),Id(r,i+1),r==Rings?1.f:.55f,r==Rings?1.f:1.02f);
	// guy threads: from the frame out to whatever is really there
	int Held=0;for(int i=0;i<Spokes;i++){const int o=Id(Rings,i);if(!Pin[o])continue;const FVector d=(X[o]-X[0]).GetSafeNormal();FHitResult Ht;if(GetWorld()->LineTraceSingleByChannel(Ht,X[o],X[o]+d*1500,ECC_GameTraceChannel1)){Pin[o]=false;X.Add(Ht.ImpactPoint);Pin.Add(true);C.Add({o,X.Num()-1,(float)Ht.Distance*.985f,1.f,false});Held++;}else Pin[o]=false;}
	if(Held<3){UE_LOG(LogUG,Warning,TEXT("web at %s found only %d holds"),*GetActorLocation().ToString(),Held);for(int i=0;i<Spokes;i+=3)Pin[Id(Rings,i)]=true;}
	Px=X;R=X;for(int i=0;i<X.Num();i++)Bead.Add(Q.FRand()<.62f?Q.FRandRange(1.8f,5.2f):0);
	Silk=Ism(this,LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cylinder.Cylinder")),LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Jelly/M_Silk.M_Silk")),false);Beads=Ism(this,LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere")),LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Jelly/M_Water.M_Water")),false);
	TArray<FTransform> A;A.Init(FTransform::Identity,C.Num());Silk->AddInstances(A,false,true);A.Init(FTransform::Identity,X.Num());Beads->NumCustomDataFloats=1;Beads->AddInstances(A,false,true);for(int i=0;i<X.Num();i++)Beads->SetCustomDataValue(i,0,FMath::Max(1.f,Bead[i]));Beads->MarkRenderStateDirty();Energy=1;
}
void AWeb::Tick(float Dt)
{
	Super::Tick(Dt);Dt=FMath::Clamp(Dt,.004f,.033f);auto*j=Jel(this);if(!j)return;const FVector Cj=j->Com(),V=j->Vel();const float Rj=50*j->Size+3,dj=FVector::Dist(Cj,GetActorLocation());Energy=FMath::Max(0.f,Energy-Dt*.5f);if(dj>4500&&Energy<=0)return;
	const float t=GetWorld()->GetTimeSeconds();const FVector Air=Wind(GetActorLocation(),t)*.9f;const bool Near=dj<Radius+Rj+60;int Hit=0;FVector Push=FVector::ZeroVector,At=FVector::ZeroVector;
	const int Sub=2;const float h=Dt/Sub;for(int q=0;q<Sub;q++)
	{
		for(int i=0;i<X.Num();i++){if(Pin[i])continue;const FVector v=(X[i]-Px[i])*FMath::Exp(-2.4f*h);Px[i]=X[i];X[i]+=v+(FVector(0,0,-22)*(1+Bead[i]*.2f)+Air*(1+.5f*FMath::Sin(i*1.7f+t*2)))*h*h*3;}
		for(int it=0;it<7;it++)for(auto&c:C){if(c.Cut)continue;FVector d=X[c.B]-X[c.A];const float l=d.Size();if(l<=c.L||l<.01f)continue;const float wa=Pin[c.A]?0:1,wb=Pin[c.B]?0:1;if(wa+wb==0)continue;d*=(l-c.L)/l*c.K/(wa+wb);X[c.A]+=d*wa;X[c.B]-=d*wb;}
		if(Near)for(int i=0;i<X.Num();i++){if(Pin[i])continue;const FVector d=X[i]-Cj;const float l=d.Size();if(l<Rj){X[i]=Cj+d/FMath::Max(l,.1f)*Rj;if(q==0){Hit++;Push+=R[i]-X[i];At+=X[i];}}}
	}
	if(Hit>2)
	{
		const FVector P=Push/Hit;const float n=FMath::Min(1.f,Hit/11.f),Sp=V.Size();if(Catch<=0&&Sp>120){UGSound(this,"leaf_brush",Cj,.5f);Say(GetWorld(),"web",TEXT("I'm stuck in a web! It's like the world's worst trampoline."));if(auto*G=AGoo::Get(GetWorld()))G->Burst(At/Hit,-V.GetSafeNormal(),Sp*.5f,14,.3f,1.1f,FVector::ZeroVector);if(auto*W=AWet::Get(GetWorld()))W->Add(Cj-FVector(0,0,90),90,.2f);}Catch=.5f;Energy=2;Shake=At/Hit;
		j->Kick((P*62*n-V*(FVector::DotProduct(V,P)<0?.4f:1.1f)*n)*Dt);
		if((j->Essence==EEssence::Frost&&Sp>420)||Sp>1650||P.Size()>Radius*.62f){int cut=0;for(auto&c:C)if(!c.Cut&&FVector::DistSquared((X[c.A]+X[c.B])*.5f,Cj)<FMath::Square(Rj+16)&&RR(0,1)<.6f){c.Cut=true;cut++;}if(cut){if(!bTorn)Say(GetWorld(),"torn",TEXT("Sorry, spider! It was a really good web."));bTorn=true;Mend=26;}}
	}
	Catch-=Dt;if(bTorn){Mend-=Dt;if(Mend<0){Mend=.10f;bool More=false;for(auto&c:C)if(c.Cut){c.Cut=false;More=true;Shake=X[c.A];Energy=FMath::Max(Energy,.4f);break;}if(!More)bTorn=false;}}
	for(int i=0;i<C.Num();i++){auto&c=C[i];const FVector d=X[c.B]-X[c.A];const float l=d.Size();Silk->UpdateInstanceTransform(i,c.Cut||l<.1f?Hid:FTransform(FRotationMatrix::MakeFromZ(d/l).ToQuat(),(X[c.A]+X[c.B])*.5f,FVector(c.K>.9f?.017f:.011f,c.K>.9f?.017f:.011f,l/100)),true,false,true);}
	for(int i=0;i<X.Num();i++){const float b=Bead[i]*(1+.12f*FMath::Sin(t*3+i));Beads->UpdateInstanceTransform(i,b<=0?Hid:FTransform(FQuat::Identity,X[i]-FVector(0,0,b*.5f),FVector(b*.02f,b*.02f,b*.023f)),true,false,true);}
}
// ---- spider
void ASpider::BeginPlay(){Super::BeginPlay();Rig(TEXT("spider"));}
void ASpider::Tick(float Dt)
{
	Super::Tick(Dt);Dt=FMath::Min(Dt,.033f);if(!Web)return;const FTransform M=Web->GetActorTransform();const FVector Hb=Web->Hub();const FVector L=M.InverseTransformPosition(Web->Shake),H=M.InverseTransformPosition(Hb);const bool Go=Web->Energy>.25f&&Web->Catch<-.4f;if(Web->Catch>0){To=FVector2D(H.Y,H.Z)+(FVector2D(H.Y,H.Z)-FVector2D(L.Y,L.Z)).GetSafeNormal()*Web->Radius*.35f;}else if(Go)To=FVector2D(L.Y,L.Z)*.8f;else if(T>7)To=FVector2D(H.Y,H.Z);if(Go||Web->Catch>0)T=0;
	const FVector2D d=To-At;const float l=d.Size(),sp=l>14?(Web->Catch>0?560.f:170.f):0;if(sp>0){At+=d/l*FMath::Min(l,sp*Dt);Face=FMath::Lerp(Face,Face+FMath::FindDeltaAngleRadians(Face,FMath::Atan2(d.Y,d.X)),1-FMath::Exp(-8*Dt));Gait+=Dt*sp/75;}
	const FVector X=M.TransformVectorNoScale(FVector(0,FMath::Cos(Face),FMath::Sin(Face))),Nn=M.TransformVectorNoScale(FVector(1,0,0));const float shiver=FMath::Clamp(Web->Energy,0.f,1.f)*3*FMath::Sin(Clock*41);SetActorLocationAndRotation(M.TransformPosition(FVector(6+shiver+(Hb.X-GetActorLocation().X)*0,At.X,At.Y)),FRotationMatrix::MakeFromXZ(X,Nn).ToQuat());
	for(int i=0;i<4;i++)for(int s=0;s<2;s++){const TCHAR*k=s?TEXT("R"):TEXT("L");const float ph=Gait*6.283f+((i+s)%2)*3.1416f;if(auto*p=P(FString::Printf(TEXT("femur_%d_%s"),i,k)))p->A=(sp>0?.30f*FMath::Sin(ph):.02f*FMath::Sin(Clock*.8f+i));if(auto*p=P(FString::Printf(TEXT("tibia_%d_%s"),i,k)))p->A=sp>0?.20f*FMath::Max(0.f,FMath::Cos(ph)):0;}for(int s=0;s<2;s++)if(auto*p=P(s?TEXT("palp_R"):TEXT("palp_L")))p->A=.2f*FMath::Sin(Clock*6+s*3);Pose();
}
// ---- ants
AAnts::AAnts(){PrimaryActorTick.bCanEverTick=true;RootComponent=CreateDefaultSubobject<USceneComponent>("Root");RootComponent->SetMobility(EComponentMobility::Movable);}
void AAnts::Put(int32 M,int32 I,const FTransform&T){Isms[M]->UpdateInstanceTransform(I,T,true,false,true);}
void AAnts::BeginPlay()
{
	Super::BeginPlay();for(int k=0;k+1<Path.Num();k++){const FVector a=Path[k],b=Path[k+1];const int n=FMath::Max(1,int(FVector::Dist(a,b)/22));for(int i=0;i<n;i++){FVector p=FMath::Lerp(a,b,i/(float)n);const FVector s=FVector::CrossProduct((b-a).GetSafeNormal(),FVector::UpVector);p+=s*(28*FMath::Sin((Pt.Num())*.11f)+11*FMath::Sin(Pt.Num()*.37f));FHitResult H;if(GetWorld()->LineTraceSingleByChannel(H,p+FVector(0,0,160),p-FVector(0,0,320),ECC_GameTraceChannel1)){Pt.Add(H.ImpactPoint);Nr.Add(H.ImpactNormal);}}}
	if(Pt.Num()<4)return;for(int p=0;p<3;p++)for(int i=1;i+1<Pt.Num();i++){Nr[i]=(Nr[i-1]+Nr[i]*2+Nr[i+1]).GetSafeNormal();Pt[i].Z=FMath::Max(Pt[i].Z-1.5,(Pt[i-1].Z+Pt[i].Z*2+Pt[i+1].Z)*.25);}Len=(Pt.Num()-1)*22.f;
	const TCHAR*M[]={TEXT("SM_AN_Body"),TEXT("SM_AN_LegF"),TEXT("SM_AN_Leg"),TEXT("SM_AN_LegR"),TEXT("SM_AN_Antenna"),TEXT("SM_Perlite_A")};for(int k=0;k<6;k++){auto*I=Ism(this,Ms(M[k]),nullptr,k==0||k==5);TArray<FTransform> X;X.Init(Hid,Count*(k==0||k==5?1:2));I->AddInstances(X,false,true);Isms.Add(I);}
	for(int i=0;i<Count;i++){FAnt a;a.Dir=i%2?1:-1;a.S=RR(0,Len);a.Off=a.Dir*RR(3,17);a.OffV=0;a.Sp=RR(72,112);a.Gait=RR(0,1);a.Fear=0;a.Ph=RR(0,9);a.Crumb=a.Dir<0&&RR(0,1)<.7f;A.Add(a);}
}
void AAnts::Tick(float Dt)
{
	Super::Tick(Dt);if(!A.Num())return;Dt=FMath::Min(Dt,.033f);auto*j=Jel(this);if(!j)return;const FVector C=j->Com();const float R=50*j->Size;if(FVector::Dist(C,Pt[Pt.Num()/2])>5200)return;
	if(!bBound){bBound=true;j->OnEvent.AddWeakLambda(this,[this](const FJellyEvent&E){if(E.Kind==FJellyEvent::Splat&&E.Power>380)for(auto&a:A){const int i=FMath::Clamp(int(a.S/22),0,Pt.Num()-1);const float d=FVector::Dist(Pt[i],E.P);if(d<E.Power*.6f){a.Fear=RR(1.5f,3.5f);a.OffV+=(a.Off>0?1:-1)*RR(120,320);Say(GetWorld(),"ants",TEXT("I've messed up the ants' line. They're sorting it out already, look."));}}});}
	const float t=GetWorld()->GetTimeSeconds();for(int i=0;i<A.Num();i++)
	{
		auto&a=A[i];a.Fear=FMath::Max(0.f,a.Fear-Dt);const float hurry=1+1.7f*FMath::Min(1.f,a.Fear);const bool Stop=a.Fear<=0&&FMath::Sin(t*.7f+a.Ph*3)>.96f;const float v=Stop?0:a.Sp*hurry;a.S+=a.Dir*v*Dt;if(a.S<0||a.S>Len){a.Dir*=-1;a.S=FMath::Clamp(a.S,0.f,Len);a.Crumb=a.Dir<0&&RR(0,1)<.75f;}
		const float f=a.S/22;const int k=FMath::Clamp(int(f),0,Pt.Num()-2);const float u=f-k;FVector P=FMath::Lerp(Pt[k],Pt[k+1],u),Nn=FMath::Lerp(Nr[k],Nr[k+1],u).GetSafeNormal(),Tn=(Pt[k+1]-Pt[k]).GetSafeNormal();const FVector Sd=FVector::CrossProduct(Tn,Nn);const FVector Here=P+Sd*a.Off;
		FVector dv=Here-C;dv-=Nn*FVector::DotProduct(dv,Nn);const float dl=dv.Size();if(dl<R+55&&FVector::Dist(Here,C)<R+90){const float s=FVector::DotProduct(dv,Sd);a.OffV+=(s>=0?1:-1)*(R+70-dl)*22*Dt;a.Fear=FMath::Max(a.Fear,.5f);}a.OffV+=((a.Dir*(9+5*FMath::Sin(t*.6f+a.Ph))-a.Off)*(a.Fear>0?.8f:5.f)-a.OffV*3.f)*Dt;a.Off=FMath::Clamp(a.Off+a.OffV*Dt,-210.f,210.f);
		FVector G=P+Sd*a.Off;if(FMath::Abs(a.Off)>24){FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(Ant),false,j);if(GetWorld()->LineTraceSingleByChannel(H,G+Nn*60,G-Nn*150,ECC_GameTraceChannel1,Q)){G=H.ImpactPoint;Nn=H.ImpactNormal;}}
		const FVector Fw=(Tn*a.Dir*FMath::Max(v,8.f)+Sd*a.OffV).GetSafeNormal();const FTransform M(FRotationMatrix::MakeFromXZ(Fw,Nn).ToQuat(),G);a.Gait+=Dt*(v+FMath::Abs(a.OffV))/17;Put(0,i,M);
		static const float Lx[]={5.5f,1.f,-4.5f},Ly[]={3,-2,4};for(int l=0;l<3;l++)for(int s=0;s<2;s++){const float ph=a.Gait*6.283f+((l+s)%2)*3.1416f,an=.42f*FMath::Sin(ph)+FMath::DegreesToRadians(Ly[l]);Put(1+l,i*2+s,FTransform(FQuat(FVector::UpVector,s?an:-an),FVector(Lx[l],s?3.2f:-3.2f,7.6f+1.6f*FMath::Max(0.f,FMath::Cos(ph))),FVector(1,s?-1:1,1))*M);}
		for(int s=0;s<2;s++){const float w=.35f*FMath::Sin(t*9+a.Ph+s*2)+(Stop?.3f*FMath::Sin(t*17):0);Put(4,i*2+s,FTransform(FQuat(FVector::UpVector,w),FVector(22.2f,s?2.2f:-2.2f,13.5f),FVector(1,s?-1:1,1))*M);}
		Put(5,i,a.Crumb?FTransform(FQuat(FVector(.3f,.5f,.8f).GetSafeNormal(),a.Ph),FVector(31,0,15),FVector(.085f))*M:Hid);
	}
}
// ---- ladybird
void ALadybird::BeginPlay(){SizeR=70*Size;Super::BeginPlay();Rig(TEXT("ladybird"));Clock=RR(0,9);T=RR(0,5);}
void ALadybird::Up(const FVector&From){if(Fly>0)return;for(int k=0;k<14;k++){FVector g=Home+FVector(RR(-750,750),RR(-600,600),RR(0,260));FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(Lady),false,this);if(GetWorld()->LineTraceSingleByChannel(H,g+FVector(0,0,320),g-FVector(0,0,700),ECC_GameTraceChannel1,Q)&&H.ImpactNormal.Z>.75f&&FVector::Dist(H.ImpactPoint,From)>420){A0=GetActorLocation();B0=H.ImpactPoint;Len=FMath::Max(2.f,(float)FVector::Dist(A0,B0)/330);Fly=.001f;UGSound(this,"wing_whirr",A0,.9f);return;}}}
void ALadybird::Struck(const FVector&P,const FVector&V,float S,bool F){Up(P);Say(GetWorld(),"lady",TEXT("Bye, ladybird!"));}
void ALadybird::Tick(float Dt)
{
	Super::Tick(Dt);Dt=FMath::Min(Dt,.033f);auto*j=J();if(!j)return;const FVector Me=GetActorLocation();const float d=FVector::Dist(j->Com(),Me);if(d>6000&&Fly<=0)return;float leg=1,flap=0;
	if(Fly>0)
	{
		Fly+=Dt;const float pre=.45f,f=FMath::Clamp((Fly-pre)/Len,0.f,1.f);Op=FMath::FInterpTo(Op,f<.97f?1.f:0.f,Dt,9);flap=Fly>pre*.5f&&f<1?1:0;leg=.2f;if(Fly>pre){const float e=FMath::SmoothStep(0.f,1.f,f);FVector p=FMath::Lerp(A0,B0,e)+FVector(0,0,FMath::Sin(f*3.1416f)*330)+Wind(Me,Clock*3)*FMath::Sin(f*3.1416f)*1.2f;const FVector v=(p-Me);if(v.Size2D()>.5f)Yaw=FMath::RInterpTo(FRotator(0,Yaw,0),FRotator(0,v.Rotation().Yaw,0),Dt,5).Yaw;SetActorLocationAndRotation(p,FRotator(24*FMath::Sin(f*3.1416f),Yaw,0));N=FVector::UpVector;}if(f>=1&&Op<.06f){Fly=0;Goal=GetActorLocation();T=0;}
	}
	else{if(FVector::Dist2D(Goal,Me)<60||T>8){T=0;Goal=Me+FVector(RR(-330,330),RR(-330,330),0);}if(FMath::Sin(Clock*.4f)<.55f){if(Walk(Dt,Goal,64,80))T=9;}else{leg=0;Vel=FVector::ZeroVector;}Op=FMath::FInterpTo(Op,FMath::Sin(Clock*.23f)>.985f?.4f:0.f,Dt,6);if(d<170+50*j->Size&&j->Vel().Size()>330)Up(j->Com());}
	for(int s=0;s<2;s++){const TCHAR*k=s?TEXT("R"):TEXT("L");if(auto*p=P(FString::Printf(TEXT("elytron_%s"),k)))p->A=-1.25f*Op;if(auto*p=P(FString::Printf(TEXT("wing_%s"),k))){p->A=-1.35f*Op;p->Extra=FQuat(FVector::ForwardVector,flap*.8f*FMath::Sin(Clock*230+s*3.1416f));if(auto*C=p->C.Get())C->SetVisibility(Op>.08f);}for(int i=0;i<3;i++)if(auto*p=P(FString::Printf(TEXT("leg_%d_%s"),i,k)))p->A=.34f*leg*FMath::Sin(Gait*6.283f+((i+s)%2)*3.1416f);}Pose();
}
// ---- moth
void AMoth::BeginPlay(){Super::BeginPlay();Rig(TEXT("moth"));for(auto&p:Parts)if(auto*C=p.C.Get())C->SetCollisionEnabled(ECollisionEnabled::NoCollision);Clock=RR(0,9);}
void AMoth::Tick(float Dt)
{
	Super::Tick(Dt);Dt=FMath::Min(Dt,.033f);auto*j=J();if(!j)return;const FVector Me=GetActorLocation();const float dj=FVector::Dist(j->Com(),Me);if(dj>6500)return;const bool Lure=j->Essence==EEssence::Glow&&dj<3200;if(Lure&&dj<420)Say(GetWorld(),"moth",TEXT("The moths love me when I'm glowing. I'm famous!"));
	const FVector C=Lure?j->Com()+FVector(0,0,70):Home;const float r=Lure?130+50*j->Size:240;const FVector g=C+FVector(FMath::Cos(Clock*1.9f)*r,FMath::Sin(Clock*2.3f)*r,60+80*FMath::Sin(Clock*1.3f))+FVector(FMath::Sin(Clock*7.1f),FMath::Sin(Clock*6.3f+1),FMath::Sin(Clock*8.7f))*46;
	if(Rest<=0&&!Lure&&FMath::Fmod(Clock,17.f)<Dt)Rest=RR(4,8);if(Lure||(dj<260&&j->Vel().Size()>250))Rest=0;Rest-=Dt;FVector n=Me;
	if(Rest>0){FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(Moth),false,this);if(GetWorld()->LineTraceSingleByChannel(H,Me+FVector(0,0,20),Me-FVector(0,0,900),ECC_GameTraceChannel1,Q))n=FMath::VInterpConstantTo(Me,H.ImpactPoint+FVector(0,0,1),Dt,210);V=FVector::ZeroVector;Fold=FMath::FInterpTo(Fold,n.Equals(Me,1)?1.f:0.f,Dt,3);}
	else{Fold=FMath::FInterpTo(Fold,0.f,Dt,9);V+=((g-Me)*7-V*3.2f)*Dt;V=V.GetClampedToMaxSize(620);n=Me+V*Dt;}
	if(V.Size2D()>25)Yaw=FMath::RInterpTo(FRotator(0,Yaw,0),FRotator(0,V.Rotation().Yaw,0),Dt,6).Yaw;SetActorLocationAndRotation(n,FRotator((1-Fold)*18,Yaw,0));const float fl=FMath::Lerp(1.05f*FMath::Sin(Clock*62),.16f*FMath::Sin(Clock*1.4f)-.05f,Fold);
	for(int s=0;s<2;s++){const TCHAR*k=s?TEXT("R"):TEXT("L");if(auto*p=P(FString::Printf(TEXT("wing_%s"),k)))p->A=-fl-.15f*(1-Fold);if(auto*p=P(FString::Printf(TEXT("hindwing_%s"),k)))p->A=-fl*.8f;if(auto*p=P(FString::Printf(TEXT("antenna_%s"),k)))p->A=.12f*FMath::Sin(Clock*3+s);}Pose();if(Rest<=0&&FMath::Fmod(Clock,.22f)<Dt)if(auto*G=AGoo::Get(GetWorld()))G->Dust(n,FVector::DownVector,30,1,7,FLinearColor(.62f,.6f,.5f));
}
// ---- worm
void AWorm::BeginPlay(){Super::BeginPlay();Rig(TEXT("worm"));C=Home;F=FVector::ForwardVector;for(auto&p:Parts)if(auto*k=p.C.Get()){k->SetCollisionEnabled(ECollisionEnabled::NoCollision);k->SetVisibility(false);}}
FVector AWorm::On(float s,FVector&Tan,FVector&Up)const{const float L=3.1416f*R;if(s<0){Tan=FVector::UpVector;Up=-F;return C-F*R+FVector(0,0,s);}if(s>L){Tan=FVector::DownVector;Up=F;return C+F*R-FVector(0,0,s-L);}const float a=s/R;const FVector Sd=FVector::CrossProduct(FVector::UpVector,F);const float w=16*FMath::Sin(s*.021f-Clock*1.1f)*FMath::Sin(a);Tan=(F*FMath::Sin(a)+FVector::UpVector*FMath::Cos(a)*.62f+Sd*.25f*FMath::Cos(s*.021f-Clock*1.1f)).GetSafeNormal();Up=(-F*FMath::Cos(a)+FVector::UpVector*FMath::Sin(a)).GetSafeNormal();return C-F*R*FMath::Cos(a)+FVector(0,0,R*.62f*FMath::Sin(a))+Sd*w;}
void AWorm::Tick(float Dt)
{
	Super::Tick(Dt);Dt=FMath::Min(Dt,.033f);auto*j=J();if(!j||FVector::Dist(j->Com(),Home)>5000)return;if(!bBound){bBound=true;j->OnEvent.AddWeakLambda(this,[this](const FJellyEvent&E){if(E.Kind==FJellyEvent::Splat&&E.Power>300&&bOut&&FVector::Dist(E.P,C)<1100){Sp=460;Say(GetWorld(),"worm",TEXT("It curls up when you tickle it!"));}});}
	const float Seg=60*Size;const int n=Parts.Num();const float Body=Seg*n;if(!bOut){Wait-=Dt;if(Wait>0)return;for(int k=0;k<10;k++){const FVector g=Home+FVector(RR(-1,1),RR(-1,1),0)*Range;const float y=RR(0,6.28f);const FVector f(FMath::Cos(y),FMath::Sin(y),0);FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(Worm),false,this);if(FVector::Dist(g,j->Com())<260||!GetWorld()->LineTraceSingleByChannel(H,g+FVector(0,0,300),g-FVector(0,0,300),ECC_GameTraceChannel1,Q))continue;C=H.ImpactPoint-FVector(0,0,22);F=f;R=RR(130,200);S=-40;Sp=70;bOut=true;for(auto&p:Parts)if(auto*c=p.C.Get())c->SetVisibility(true);if(auto*G=AGoo::Get(GetWorld()))G->Dust(C-F*R+FVector(0,0,26),FVector::UpVector,160,9,22,FLinearColor(.12f,.08f,.05f));break;}if(!bOut)Wait=1;return;}
	const float pulse=.65f+.55f*FMath::Sin(Clock*2.6f);S+=Sp*pulse*Dt;Sp=FMath::FInterpTo(Sp,70.f,Dt,.25f);if(S-Body>3.1416f*R+60){bOut=false;Wait=RR(5,14);for(auto&p:Parts)if(auto*c=p.C.Get())c->SetVisibility(false);return;}
	for(int i=0;i<n;i++){FVector Tn,U;const float s=S-i*Seg;const FVector p=On(s,Tn,U);const float w=1+.12f*FMath::Sin(Clock*5.2f+i*.85f);if(auto*c=Parts[i].C.Get())c->SetWorldTransform(FTransform(FRotationMatrix::MakeFromXZ(Tn,U).ToQuat(),p,FVector(Size/w,Size*w,Size*w)));}
}
// ---- the watch
void AWatch::BeginPlay(){Super::BeginPlay();Rig(TEXT("watch"));}
void AWatch::Struck(const FVector&P,const FVector&V,float S,bool F){Say(GetWorld(),"watch",TEXT("It's still going! I bet the little folk downstairs have been winding it."));}
void AWatch::Tick(float Dt)
{
	Super::Tick(Dt);if(T>1){T-=1;Beat=1;Ang+=.10472f;auto*j=J();if(j&&FVector::Dist(j->Com(),GetActorLocation())<1800)UGSound(this,"ui_move",GetActorLocation(),.35f,.55f);}Beat=FMath::Max(0.f,Beat-Dt*5);Show=FMath::FInterpTo(Show,Ang,Dt,22);const float k=.018f*FMath::Sin(Beat*26)*Beat;if(auto*m=P(TEXT("minute_hand")))m->A=Show+k;if(auto*h=P(TEXT("hour_hand")))h->A=(Show+k*.3f)/12;Pose();
}
// ---- sundew
ASundew::ASundew(){PrimaryActorTick.bCanEverTick=true;Rosette=CreateDefaultSubobject<UStaticMeshComponent>("Rosette");RootComponent=Rosette;Rosette->SetMobility(EComponentMobility::Movable);Rosette->SetGenerateOverlapEvents(false);Rosette->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);}
void ASundew::BeginPlay(){Super::BeginPlay();Rosette->SetStaticMesh(Ms(TEXT("SM_Sundew")));auto O=Js(TEXT("sundew.json"));if(!O)return;for(auto&v:O->GetArrayField(TEXT("paddles"))){auto o=v->AsObject();auto*C=NewObject<UStaticMeshComponent>(this);C->SetStaticMesh(Ms(o->GetStringField(TEXT("mesh"))));C->SetMobility(EComponentMobility::Movable);C->SetGenerateOverlapEvents(false);C->SetCollisionEnabled(ECollisionEnabled::QueryOnly);C->SetupAttachment(Rosette);const FQuat q=Eul(o->GetArrayField(TEXT("rot_euler_deg_xyz")));C->SetRelativeTransform(FTransform(q,Pos(o->GetArrayField(TEXT("pos_m"))),FVector(o->GetNumberField(TEXT("scale")))));C->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);C->RegisterComponent();Pad.Add(C);R0.Add(q);Cl.Add(0);}}
void ASundew::Tick(float Dt)
{
	Super::Tick(Dt);Dt=FMath::Min(Dt,.033f);auto*j=Jel(this);if(!j)return;const FVector C=j->Com();const float d=FVector::Dist(C,GetActorLocation());if(d>4000)return;Free-=Dt;const bool Slip=j->In.Clench||j->Essence==EEssence::Frost;if(Slip&&Held>.6f)Free=2.5f;const float t=GetWorld()->GetTimeSeconds();int n=0;
	for(int i=0;i<Pad.Num();i++){const FVector Bl=Pad[i]->GetComponentTransform().TransformPosition(FVector(205,0,50));const bool On=FVector::Dist(C,Bl)<50*j->Size+95&&Free<=0;if(On)n++;Cl[i]=FMath::FInterpConstantTo(Cl[i],On?1.f:0.f,Dt,On?.55f:.16f);Pad[i]->SetRelativeRotation(R0[i]*FQuat(FVector::RightVector,-(Cl[i]*1.05f+.02f*FMath::Sin(t*.8f+i))));}
	if(n>0){Held+=Dt;j->Kick((-j->Vel()*FMath::Min(1.f,Held)*3.4f+(GetActorLocation()+FVector(0,0,90)-C)*1.6f)*Dt);if(Held>.8f)Say(GetWorld(),"sundew",TEXT("Yuck, that's glue, not dew! Hold R and I'll wriggle out."));}else Held=FMath::Max(0.f,Held-Dt*2);
}
