#include "Goo.h"
#include "Jelly.h"
#include "Wet.h"
#include "Underglass.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/DecalComponent.h"
#include "Engine/StaticMesh.h"
#include "Camera/CameraComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Async/ParallelFor.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Materials/MaterialInterface.h"
#include "ProceduralMeshComponent.h"
AGoo* AGoo::Get(const UWorld*W){for(TActorIterator<AGoo>It(W);It;++It)return *It;return nullptr;}
AGoo::AGoo()
{
	PrimaryActorTick.bCanEverTick=true;PrimaryActorTick.TickGroup=TG_PostPhysics;RootComponent=CreateDefaultSubobject<USceneComponent>("Root");
	auto Mk=[&](const TCHAR*N,int32 Data){auto*M=CreateDefaultSubobject<UInstancedStaticMeshComponent>(N);M->SetupAttachment(RootComponent);M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->SetCastShadow(false);M->NumCustomDataFloats=Data;M->bAffectDistanceFieldLighting=false;M->SetCanEverAffectNavigation(false);return M;};
	DropMesh=Mk(TEXT("Drops"),2);DropMesh->SetCastShadow(true);StrandMesh=Mk(TEXT("Strands"),2);DustMesh=Mk(TEXT("Dust"),6);Motes=Mk(TEXT("Motes"),1);
	LiquidMesh=CreateDefaultSubobject<UProceduralMeshComponent>("Liquid");LiquidMesh->SetupAttachment(RootComponent);LiquidMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);LiquidMesh->bUseAsyncCooking=false;LiquidMesh->SetCastShadow(true);LiquidMesh->bAffectDistanceFieldLighting=false;LiquidMesh->SetBoundsScale(2);
}
void AGoo::BeginPlay()
{
	Super::BeginPlay();auto SM=[](const TCHAR*P){return LoadObject<UStaticMesh>(nullptr,P);};auto Mt=[](const TCHAR*P){return LoadObject<UMaterialInterface>(nullptr,P);};
	DropMesh->SetStaticMesh(SM(TEXT("/Engine/BasicShapes/Sphere.Sphere")));DropMesh->SetMaterial(0,Mt(TEXT("/Game/Jelly/M_GooDrop.M_GooDrop")));StrandMesh->SetStaticMesh(SM(TEXT("/Engine/BasicShapes/Cylinder.Cylinder")));StrandMesh->SetMaterial(0,Mt(TEXT("/Game/Jelly/M_GooStrand.M_GooStrand")));
	DustMesh->SetStaticMesh(SM(TEXT("/Engine/BasicShapes/Plane.Plane")));DustMesh->SetMaterial(0,Mt(TEXT("/Game/Jelly/M_Dust.M_Dust")));Motes->SetStaticMesh(SM(TEXT("/Engine/BasicShapes/Plane.Plane")));Motes->SetMaterial(0,Mt(TEXT("/Game/Jelly/M_Motes.M_Motes")));
	StainMat=Mt(TEXT("/Game/Jelly/M_GooStain.M_GooStain"));World_=LoadObject<UMaterialParameterCollection>(nullptr,TEXT("/Game/Mat/MPC_World.MPC_World"));
	LiquidMesh->SetMaterial(0,Mt(TEXT("/Game/Jelly/M_Goo.M_Goo")));LiquidMesh->SetUsingAbsoluteLocation(true);LiquidMesh->SetWorldLocation(FVector::ZeroVector);
	auto Par=[](int n,const std::function<void(int)>&f){ParallelFor(TEXT("Goo"),n,16,[&](int32 i){f(i);});};Liquid.Parallel=Par;Skin_.Parallel=Par;Liquid.Max=850;
	Liquid.Cast=[this](const Gel::V3&A,const Gel::V3&B,bool){Gel::GooHit h;FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(GooLiquid),false,J.Get());if(!GetWorld()->LineTraceSingleByChannel(H,FVector(A.x,A.y,A.z),FVector(B.x,B.y,B.z),ECC_GameTraceChannel1,Q)||H.bStartPenetrating)return h;h.Hit=true;h.P=Gel::V3(H.ImpactPoint.X,H.ImpactPoint.Y,H.ImpactPoint.Z);h.N=Gel::V3(H.ImpactNormal.X,H.ImpactNormal.Y,H.ImpactNormal.Z);
		if(auto*C=H.GetComponent())if(C->Mobility==EComponentMobility::Movable){FScopeLock L(&RideCs);if(int32*k=RideOf.Find(C))h.Body=*k;else{h.Body=Rides.Add({C,C->GetComponentTransform()});RideOf.Add(C,h.Body);}}return h;};
	TArray<FTransform> T;for(int i=0;i<1400;i++)T.Add(FTransform(FQuat::Identity,FVector(Rs.FRandRange(-1,1),Rs.FRandRange(-1,1),Rs.FRandRange(-1,1))*1100.f,FVector(.01f)));Motes->AddInstances(T,false);for(int i=0;i<T.Num();i++)Motes->SetCustomDataValue(i,0,Rs.FRand());Motes->SetBoundsScale(50);Motes->MarkRenderStateDirty();
	for(int i=0;i<72;i++){Decals.Add(MakeStain());}
}
UDecalComponent*AGoo::MakeStain(){auto*D=NewObject<UDecalComponent>(this);D->SetupAttachment(RootComponent);D->SetUsingAbsoluteLocation(true);D->SetUsingAbsoluteRotation(true);D->DecalSize=FVector(12,40,40);D->SetFadeScreenSize(.004f);D->SetVisibility(false);D->RegisterComponent();if(StainMat)D->SetDecalMaterial(StainMat);return D;}
void AGoo::Stain(const FVector&P,const FVector&N,float Size,float Life)
{
	if(!Decals.Num())return;if(!IsValid(Decals[NextDecal])||!Decals[NextDecal]->IsRegistered())Decals[NextDecal]=MakeStain();/* a faded decal deletes itself */UDecalComponent*D=Decals[NextDecal].Get();NextDecal=(NextDecal+1)%Decals.Num();D->DecalSize=FVector(10,Size,Size);D->SetWorldLocationAndRotation(P,(FRotationMatrix::MakeFromX(-N).ToQuat()*FQuat(FVector::ForwardVector,Rs.FRandRange(0,UE_TWO_PI))).Rotator());D->SetVisibility(true);D->SetFadeOut(Life*.45f,Life*.55f,false);D->MarkRenderStateDirty();
}
void AGoo::Burst(const FVector&P,const FVector&N,float Pow,int32 Count,float RMin,float RMax,const FVector&Carry)
{
	const FVector A=FVector::CrossProduct(N,FMath::Abs(N.Z)<.9f?FVector::UpVector:FVector::ForwardVector).GetSafeNormal(),B=FVector::CrossProduct(N,A);
	for(int i=0;i<Count&&Drops.Num()<520;i++){const float a=Rs.FRandRange(0,UE_TWO_PI),s=Pow*Rs.FRandRange(.25f,.85f);const FVector o=A*FMath::Cos(a)+B*FMath::Sin(a);FDrop d;d.R=FMath::Lerp(RMin,RMax,FMath::Pow(Rs.FRand(),3.4f));d.P=P+o*Rs.FRandRange(18,42)+N*(d.R+3);d.V=o*s*.62f+N*s*Rs.FRandRange(.25f,.85f)+Carry*Rs.FRandRange(.2f,.6f);d.Life=Rs.FRandRange(9,20)+d.R;d.Yaw=a;d.Drip=Rs.FRandRange(.8f,3.f);Drops.Add(d);}
}
void AGoo::Crown(const FVector&P,const FVector&N,float Pow,int32 Count,float Ring,const FVector&Carry)
{
	// fingers of uneven length, joined by a thin sheet at the foot: the sheet tears into webs, the fingers into beads
	const FVector A=FVector::CrossProduct(N,FMath::Abs(N.Z)<.9f?FVector::UpVector:FVector::ForwardVector).GetSafeNormal(),B=FVector::CrossProduct(N,A);const int Fg=Rs.RandRange(6,10);float Am[10];for(float&a:Am)a=Rs.FRandRange(.35f,1.2f);const float Ph=Rs.FRandRange(0,UE_TWO_PI);const FVector Fw=Carry-N*FVector::DotProduct(Carry,N);const float Fs=Fw.Size();const FVector Fd=Fs>1?Fw/Fs:FVector::ZeroVector;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(GooCrown),false,J.Get());
	for(int i=0;i<Count;i++)
	{
		const float a=Rs.FRandRange(0,UE_TWO_PI),fa=FMath::Fmod(a+Ph,UE_TWO_PI)/UE_TWO_PI*Fg;const int k=FMath::Clamp((int)fa,0,Fg-1);const float lobe=FMath::Square(FMath::Sin(PI*(fa-k)))*Am[k];const float h=Rs.FRand();const FVector o=A*FMath::Cos(a)+B*FMath::Sin(a);
		const float fw=1+.55f*FMath::Clamp(Fs/500.f,0.f,1.f)*FVector::DotProduct(o,Fd);const float s=Pow*(.20f+.80f*lobe)*(.45f+.55f*h)*fw;const FVector X=P+o*Ring*(.72f+.34f*h)+N*(5+h*15);FHitResult H;if(GetWorld()->LineTraceSingleByChannel(H,P+N*14,X,ECC_GameTraceChannel1,Q))continue;
		const FVector V=o*s*.78f+N*s*(.22f+.60f*h)+Fw*.30f;Liquid.Add(Gel::V3(X.X,X.Y,X.Z),Gel::V3(V.X,V.Y,V.Z),Rs.FRandRange(2.4f,3.7f),Rs.FRandRange(16,30));
	}
}
// where the skin tears off a surface it leaves a foot of goo, tied to the body by threads until they snap
void AGoo::Tears()
{
	const auto&B=J->Body;const float Sp=J->Vel().Size();int Held=0;for(auto&d:Liquid.D)Held+=d.Held;
	for(int i=0;i<B.NS;i++){const auto&a=B.Anchors[i];if(WasOn[i]&&!a.On&&Held<60&&Sp>60&&J->Essence!=EEssence::Frost&&Rs.FRand()<.20f){const Gel::V3 f(WasP[i].X,WasP[i].Y,WasP[i].Z),x=B.X[i];const Gel::V3 e=x-f;const float l=Gel::Len(e);if(l<40){const int m=FMath::Clamp((int)(l/5)+2,2,6);for(int q=0;q<m;q++){const float t=q/float(m);Liquid.Add(f+e*t+Gel::V3(Rs.FRandRange(-2,2),Rs.FRandRange(-2,2),2),B.V[i]*(t*.7f),Rs.FRandRange(2.1f,3.1f),Rs.FRandRange(9,18));}const int k=Liquid.Add(x,B.V[i],2.6f,14);if(k>=0){Liquid.D[k].Held=true;Liquid.D[k].Hold=i;Held++;}}}WasOn[i]=a.On;if(a.On)WasP[i]=FVector(a.P.x,a.P.y,a.P.z);}
}
void AGoo::TickLiquid(float Dt)
{
	const double t0=FPlatformTime::Seconds();const auto&B=J->Body;const float JR=46*J->Size;const Gel::V3 C=B.Com;
	// goo rides whatever it sits on
	for(int r=0;r<Rides.Num();r++){auto*c=Rides[r].C.Get();if(!c){for(auto&d:Liquid.D)if(d.Body==r){d.Body=-1;d.On=false;d.Asleep=false;d.Still=0;}continue;}const FTransform Nw=c->GetComponentTransform();if(Nw.Equals(Rides[r].T,.01f))continue;const FTransform D=Rides[r].T.Inverse()*Nw;Rides[r].T=Nw;auto Mv=[&](Gel::V3&p){const FVector q=D.TransformPosition(FVector(p.x,p.y,p.z));p=Gel::V3(q.X,q.Y,q.Z);};for(auto&d:Liquid.D)if(d.Body==r&&(d.On||d.Asleep)){Mv(d.X);Mv(d.Xp);Mv(d.CP);const FVector n=D.TransformVectorNoScale(FVector(d.N.x,d.N.y,d.N.z));d.N=Gel::V3(n.X,n.Y,n.Z);if(d.N.z<.3f){d.Asleep=false;d.Still=0;}}}
	if(Rides.Num()>300&&Liquid.D.empty()){Rides.Reset();RideOf.Reset();}
	Tears();Late=FMath::Lerp(Late,(float)FApp::GetDeltaTime(),.04f);Liquid.Max=(int)FMath::GetMappedRangeValueClamped(FVector2f(.0175f,.026f),FVector2f(850,420),Late);/* a machine that is falling behind gets fewer drops, not a slower game */Acc=FMath::Min(Acc+Dt,2.001f/120.f);
	while(Acc>=1/120.f){Acc-=1/120.f;for(auto&d:Liquid.D)if(d.Held){if(d.Hold<0||d.Hold>=B.NS||d.Age>.55f){d.Held=false;continue;}d.V=B.V[d.Hold];d.X=B.X[d.Hold];}Liquid.Step(1/120.f);}
	// goo on or in the body is body: it stops being drawn there and is taken in
	for(auto&d:Liquid.D){d.Hide=d.Held;if(d.Held)continue;const Gel::V3 e=d.X-C;const float l=Gel::Len(e);if(l>JR*1.7f)continue;int w=0;float m=1e9f;for(int i=0;i<B.NS;i++){const Gel::V3 q=B.X[i]-d.X;const float k=Gel::Dot(q,q);if(k<m){m=k;w=i;}}const Gel::V3 s=B.X[w]-C;if(Gel::Dot(e,s)<Gel::Dot(s,s)+d.R*1.2f*Gel::Len(s)){d.Hide=true;if(d.Age>.35f)d.Life=FMath::Min(d.Life,d.Age);}}
	// touched again, it flows back into the body
	for(auto&d:Liquid.D){if(d.Held)continue;const Gel::V3 e=C-d.X;const float l=Gel::Len(e);if(d.Age>.7f&&l<JR+d.R*3){d.Asleep=false;d.V+=e*(9.f*Dt*60/FMath::Max(l,1.f));if(l<JR+d.R*.7f)d.Life=FMath::Min(d.Life,d.Age-1.2f);}}
	LiquidPeak=FMath::Max(LiquidPeak,(int32)Liquid.D.size());BondPeak=FMath::Max(BondPeak,(int32)Liquid.Bonds.size());
	const double t1=FPlatformTime::Seconds();const bool Ch=Skin_.Build(Liquid);const double t2=FPlatformTime::Seconds();if(Ch){const int n=Skin_.P.size();if(!n||Skin_.I.empty())LiquidMesh->ClearMeshSection(0);else{LP_.SetNumUninitialized(n);LN_.SetNumUninitialized(n);LC_.SetNumUninitialized(n);LI_.SetNumUninitialized(Skin_.I.size());for(int i=0;i<n;i++){LP_[i]=FVector(Skin_.P[i].x,Skin_.P[i].y,Skin_.P[i].z);LN_[i]=FVector(Skin_.N[i].x,Skin_.N[i].y,Skin_.N[i].z);LC_[i]=FLinearColor(FMath::Clamp(Skin_.T[i]/16.f,0.f,1.f),Skin_.A[i],0,1);}for(int i=0;i+2<LI_.Num();i+=3){LI_[i]=Skin_.I[i];LI_[i+1]=Skin_.I[i+2];LI_[i+2]=Skin_.I[i+1];}static const TArray<FVector2D> U;static const TArray<FProcMeshTangent> Tn;LiquidMesh->CreateMeshSection_LinearColor(0,LP_,LI_,LN_,U,LC_,Tn,false,false);}}
	LiquidMs=(FPlatformTime::Seconds()-t0)*1000;if(LiquidMs>LiquidWorst){LiquidWorst=LiquidMs;UE_LOG(LogUG,Display,TEXT("goo worst %.2f ms: step %.2f skin %.2f upload %.2f dots %d blocks %d/%d verts %d"),LiquidMs,(t1-t0)*1000,(t2-t1)*1000,(FPlatformTime::Seconds()-t2)*1000,(int)Liquid.D.size(),Skin_.Built,Skin_.Blocks,(int)Skin_.P.size());}
}
void AGoo::Dust(const FVector&P,const FVector&N,float Pow,int32 Count,float Size,FLinearColor Tint)
{
	const FVector A=FVector::CrossProduct(N,FMath::Abs(N.Z)<.9f?FVector::UpVector:FVector::ForwardVector).GetSafeNormal(),B=FVector::CrossProduct(N,A);
	for(int i=0;i<Count&&Puffs.Num()<220;i++){const float a=UE_TWO_PI*(i+Rs.FRand())/Count;const FVector o=A*FMath::Cos(a)+B*FMath::Sin(a);FPuff p;p.P=P+o*Rs.FRandRange(20,48)+N*Rs.FRandRange(2,10);p.V=o*Pow*Rs.FRandRange(.18f,.5f)+N*Pow*Rs.FRandRange(.02f,.12f);p.R=Size*Rs.FRandRange(.5f,1.1f);p.Life=Rs.FRandRange(.9f,2.4f);p.Seed=Rs.FRand();p.A=Rs.FRandRange(.25f,.6f)*FMath::Clamp(Pow/700.f,.15f,1.f);p.C=Tint;Puffs.Add(p);}
}
void AGoo::OnJelly(const FJellyEvent&E)
{
	if(!J.IsValid())return;const FVector V=J->Vel();auto*Wt=AWet::Get(GetWorld());const float Wn=Wt?Wt->At(E.P-E.N*12):0;const float Dry=1-FMath::Clamp(Wn*2.2f,0.f,1.f);
	if(Wt&&Wn>.3f&&E.Power>220&&(E.Kind==FJellyEvent::Splat||E.Kind==FJellyEvent::Launch)){Burst(E.P,E.N,E.Power*1.05f,FMath::Clamp((int)(E.Power*Wn/14),4,46),.3f,2.6f,V*.2f);}
	switch(E.Kind){
	case FJellyEvent::Splat:{const float Sz=J->Size;if(J->Essence!=EEssence::Frost){Crown(E.P,E.N,FMath::Min(E.Power*.86f,1050.f),FMath::Clamp((int)((E.Power-190)*.55f*FMath::Sqrt(Sz)),0,400),44*Sz,V);Burst(E.P,E.N,E.Power*1.05f,FMath::Clamp((int)((E.Power-260)/7),0,90),.35f,1.7f,V*.4f);}Dust(E.P,E.N,E.Power,(int)(Dry*FMath::Clamp((int)(E.Power/38),3,22)));if(E.Power>200)Stain(E.P-E.N*10,E.N,FMath::Clamp(40+E.Power*.055f,45.f,105.f),16);break;}
	case FJellyEvent::Launch:if(J->Essence!=EEssence::Frost)Crown(E.P,E.N,380,130,34*J->Size,FVector::ZeroVector);Burst(E.P,E.N,560,20,.4f,1.6f,FVector::ZeroVector);Dust(E.P,E.N,600,(int)(14*Dry));break;
	case FJellyEvent::Jump:Burst(E.P,E.N,260,5,.4f,1.8f,FVector::ZeroVector);Dust(E.P,E.N,260,(int)(6*Dry),20);break;
	case FJellyEvent::Peel:Burst(E.P,E.N,140,4,.4f,1.6f,V*.5f);break;case FJellyEvent::Hurt:Crown(J->Com(),FVector::UpVector,560,170,30*J->Size,V*.2f);Burst(J->Com(),FVector::UpVector,680,26,.4f,1.8f,V*.2f);break;case FJellyEvent::Puddle:Stain(E.P-E.N*20,E.N,95,14);break;default:break;}
}
void AGoo::Tick(float Dt)
{
	Super::Tick(Dt);const double t0=FPlatformTime::Seconds();UWorld*W=GetWorld();
	if(!J.IsValid()){J=Cast<AJelly>(UGameplayStatics::GetPlayerPawn(this,0));if(!J.IsValid())return;J->OnEvent.AddUObject(this,&AGoo::OnJelly);WasOn.Init(false,J->Body.NS);WasP.Init(FVector::ZeroVector,J->Body.NS);}
	Dt=FMath::Min(Dt,.05f);const auto&B=J->Body;const FVector C=J->Com(),JV=J->Vel();const float JR=48*J->Size;FCollisionQueryParams Q(SCENE_QUERY_STAT(Goo),false,J.Get());
	TickLiquid(Dt);
	// the thinnest threads are drawn as drawn-out rods; thick ones are part of the skin
	TArray<FTransform> ST;TArray<float> SD;for(auto&b:Liquid.Bonds){const Gel::V3 a=Liquid.D[b.A].X,c=Liquid.D[b.B].X;const FVector A(a.x,a.y,a.z),E(c.x,c.y,c.z);const FVector d=E-A;const float l=d.Size();if(l<Liquid.Gap*2.1f)continue;/* shorter ones are inside the skin */const auto&Da=Liquid.D[b.A];const auto&Db=Liquid.D[b.B];if((Da.On||Da.Held)&&(Db.On||Db.Held)&&l<Liquid.Gap*7)continue;/* a thread lying flat in its own puddle is just puddle */const float w=FMath::Clamp(b.W*.85f*FMath::Pow(Liquid.Gap/FMath::Max(l,Liquid.Gap),.6f),.28f,2.6f);ST.Add(FTransform(FRotationMatrix::MakeFromZ(d/l).ToQuat(),(A+E)*.5f,FVector(w/50,w/50,l/100)));SD.Add(w);SD.Add(FMath::Clamp(l/b.Max,0.f,1.f));}
	// drops
	ParallelFor(Drops.Num(),[&](int32 i){FDrop&d=Drops[i];d.Age+=Dt;if(d.Stuck){if(auto*o=d.On.Get()){if(o->Mobility==EComponentMobility::Movable){const FTransform&T=o->GetComponentTransform();d.P=T.TransformPosition(d.LP);d.N=T.TransformVectorNoScale(d.LN);}}
			d.Squash=FMath::Min(1.f,d.Squash+Dt*7);const float down=1-FMath::Abs(d.N.Z);if(d.N.Z<.8f&&d.R>1.f&&d.Age<d.Life){const FVector S=(FVector(0,0,-1)+d.N*d.N.Z).GetSafeNormal();const FVector To=d.P+S*Dt*d.R*5.f*down*FMath::Max(0.f,1.3f-d.Age*.12f);FHitResult H;if(down>.05f&&W->LineTraceSingleByChannel(H,To+d.N*4,To-d.N*5,ECC_GameTraceChannel1,Q)){d.P=H.ImpactPoint;d.N=H.ImpactNormal;d.R-=Dt*.05f*down;if(auto*o=d.On.Get()){d.LP=o->GetComponentTransform().InverseTransformPosition(d.P);d.LN=o->GetComponentTransform().InverseTransformVectorNoScale(d.N);}}}
			return;}
		d.V.Z-=980*Dt;d.V*=1-.25f*Dt;const FVector Nx=d.P+d.V*Dt;FHitResult H;if(W->LineTraceSingleByChannel(H,d.P,Nx,ECC_GameTraceChannel1,Q)){d.Stuck=true;d.P=H.ImpactPoint;d.N=H.ImpactNormal;d.On=H.GetComponent();d.Age=FMath::Min(d.Age,.4f);if(auto*o=d.On.Get()){d.LP=o->GetComponentTransform().InverseTransformPosition(d.P);d.LN=o->GetComponentTransform().InverseTransformVectorNoScale(d.N);}}else d.P=Nx;},Drops.Num()<40);
	TArray<FTransform> DT;TArray<float> DD;for(int i=Drops.Num()-1;i>=0;i--){TOptional<FDrop> Fell;FDrop&d=Drops[i];const float dj=FVector::Dist(d.P,C);
		if((d.Age>d.Life+1.2f)||d.R<.25f||(d.Age>.55f&&dj<JR+d.R*.6f&&d.R>.3f)||d.P.Z<-4000){Drops.RemoveAtSwap(i);continue;}
		if(d.Stuck&&d.N.Z<-.5f&&d.Age>d.Drip){FDrop n=d;n.Stuck=false;n.Squash=0;n.R=d.R*.62f;n.P=d.P-FVector(0,0,d.R+1);n.V=FVector::ZeroVector;n.Age=.1f;d.R*=.72f;d.Drip=d.Age+Rs.FRandRange(1.2f,3.5f);if(n.R>.4f&&Drops.Num()<520)Fell=n;}
		const float fade=FMath::Clamp((d.Life+1.2f-d.Age)/1.2f,0.f,1.f);const float r=d.R*FMath::Sqrt(fade);FQuat Rt;FVector S;FVector P=d.P;if(d.Stuck){const float k=1-FMath::Pow(1-d.Squash,3.f);Rt=FRotationMatrix::MakeFromZ(d.N).ToQuat()*FQuat(FVector::UpVector,d.Yaw);const float hang=d.N.Z<-.5f?FMath::Clamp((d.Age-d.Drip+.8f)/.8f,0.f,1.f):0;S=FVector(FMath::Lerp(1.f,1.55f+.3f*FMath::Sin(d.Yaw*3),k),FMath::Lerp(1.f,1.45f,k),FMath::Lerp(1.f,.42f,k)+hang*.9f);}
		else{const float sp=d.V.Size();const float st=FMath::Clamp(sp/900.f,0.f,1.1f);Rt=FRotationMatrix::MakeFromZ(sp>1?d.V/sp:FVector::UpVector).ToQuat();S=FVector(1-.28f*st,1-.28f*st,1+st);}
		DT.Add(FTransform(Rt,P,S*(r/50)));DD.Add(r);DD.Add(d.Yaw);if(Fell.IsSet())Drops.Add(Fell.GetValue());/* last: adding can move the array under d */}
	// dust
	const FVector Eye=J->Cam->GetComponentLocation();TArray<FTransform> PT;TArray<float> PD;for(int i=Puffs.Num()-1;i>=0;i--){auto&p=Puffs[i];p.Age+=Dt;if(p.Age>p.Life){Puffs.RemoveAtSwap(i);continue;}p.V*=FMath::Exp(-3.2f*Dt);p.V.Z+=5*Dt;const FVector away=p.P-C;const float al=away.Size();if(al<120&&JV.Size()>150)p.V+=(JV*.9f*(1-al/120))*Dt;p.P+=p.V*Dt;const float t=p.Age/p.Life;const float r=p.R*(.45f+1.5f*FMath::Sqrt(t));PT.Add(FTransform(FRotationMatrix::MakeFromZX((Eye-p.P).GetSafeNormal(),FVector::UpVector).ToQuat(),p.P,FVector(r/50)));PD.Append({p.A*(1-t)*FMath::Min(1.f,p.Age*14),p.Seed,t,p.C.R,p.C.G,p.C.B});}
	auto Push=[](UInstancedStaticMeshComponent*M,const TArray<FTransform>&T,const TArray<float>&D,int32 K){const int have=M->GetInstanceCount();if(T.Num()==have&&have){M->BatchUpdateInstancesTransforms(0,T,true,false,true);}else{if(have)M->ClearInstances();if(T.Num())M->AddInstances(T,false,true);}for(int i=0;i<T.Num();i++)M->SetCustomData(i,MakeArrayView(D.GetData()+i*K,K),false);if(T.Num())M->MarkRenderStateDirty();};
	Push(DropMesh,DT,DD,2);Push(StrandMesh,ST,SD,2);Push(DustMesh,PT,PD,6);
	// wet trail
	if(B.Touching>14&&J->Essence!=EEssence::Frost&&FVector::Dist(C,LastTrail)>34){LastTrail=C;const FVector N=J->Up();if(auto*Wt=AWet::Get(W)){Wt->Add(C-N*44*J->Size,70,.045f);Wt->Wipe(C-N*44*J->Size,105,.5f);}Stain(C-N*40*J->Size,N,Rs.FRandRange(26,38)*J->Size,9);if(JV.Size()>420){if(Rs.FRand()<.35f)Burst(C-N*30,N,160,1,.4f,1.6f,JV*.4f);if(Rs.FRand()<.4f)Dust(C-N*42,N,170,2,17);}}
	// what the plants feel: where the jelly is, and a springy memory of where it was
	PastT+=Dt;for(auto&p:Past)p.T+=Dt;if(PastT>.11f){PastT=0;Past.Insert({C,0,JR},0);if(Past.Num()>6)Past.SetNum(6);}
	if(World_){if(auto*I=W->GetParameterCollectionInstance(World_)){I->SetVectorParameterValue("Jelly",FLinearColor(C.X,C.Y,C.Z,JR*1.15f));for(int i=0;i<Past.Num();i++){const float t=Past[i].T;I->SetVectorParameterValue(*FString::Printf(TEXT("Trail%d"),i),FLinearColor(Past[i].P.X,Past[i].P.Y,Past[i].P.Z,Past[i].R*.55f*FMath::Exp(-1.8f*t)*FMath::Cos(8*t)));}}}
	Motes->SetWorldLocation(FVector::ZeroVector);Ms=(FPlatformTime::Seconds()-t0)*1000;
}
