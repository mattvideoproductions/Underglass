#include "Hold.h"
#include "Jelly.h"
#include "Living.h"
#include "Goo.h"
#include "Bot.h"
#include "Sound_.h"
#include "Underglass.h"
#include "EngineUtils.h"
#include "Engine/OverlapResult.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Kismet/GameplayStatics.h"

static float Rad(const UStaticMeshComponent*C){const FVector e=C->GetStaticMesh()->GetBounds().BoxExtent*C->GetComponentScale().GetAbs();return e.GetMax();}
AHold::AHold(){PrimaryActorTick.bCanEverTick=true;PrimaryActorTick.TickGroup=TG_PostPhysics;}
AHold*AHold::Get(const UWorld*W){for(TActorIterator<AHold>It(W);It;++It)return *It;return nullptr;}
void AHold::EndPlay(const EEndPlayReason::Type R){Items.Reset();Super::EndPlay(R);}
UStaticMeshComponent*AHold::Last() const{for(int i=Items.Num()-1;i>=0;i--)if(Items[i].C.IsValid())return Items[i].C.Get();return nullptr;}
float AHold::Weight() const{float m=0;for(auto&i:Items)m+=i.M;return m;}
bool AHold::CanHold(const UStaticMeshComponent*C,float Size) const
{
	if(!C||!C->GetStaticMesh()||!C->IsSimulatingPhysics())return false;const AActor*O=C->GetOwner();if(!O||(!O->IsA<AUGProp>()&&!O->ActorHasTag("Hold")&&!C->ComponentHasTag("Hold")))return false;if(O->ActorHasTag("NoHold"))return false;
	const float r=Rad(C),R=50*Size; // long thin things may stick out
	const FVector e=C->GetStaticMesh()->GetBounds().BoxExtent*C->GetComponentScale().GetAbs();const float mid=e.X+e.Y+e.Z-r-(float)e.GetMin();if(mid>R*.62f||r>R*1.3f)return false;float v=8*(float)(e.X*e.Y*e.Z)*.52f;for(auto&i:Items)v+=i.Vol;return Items.Num()<3&&v<R*R*R*2.4f;
}
bool AHold::Take(UStaticMeshComponent*C)
{
	if(!J.IsValid()||!CanHold(C,J->Size))return false;FItem I;I.C=C;I.P=C->Bounds.Origin;I.Q=C->GetComponentQuat();I.Dq=FQuat(FMath::VRand(),.004f);I.V=C->GetPhysicsLinearVelocity();I.R=Rad(C);I.M=C->GetMass();{const FVector e=C->GetStaticMesh()->GetBounds().BoxExtent*C->GetComponentScale().GetAbs();I.Vol=8*(float)(e.X*e.Y*e.Z)*.52f;}
	C->SetSimulatePhysics(false);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);Items.Add(I);const FVector N=(I.P-J->Com()).GetSafeNormal();
	if(auto*G=AGoo::Get(GetWorld()))G->Burst(I.P,N,150,5,.4f,1.6f,J->Vel()*.4f);UGSound(this,TEXT("peel"),I.P,.7f,.72f);J->Kick(N*30);J->LookAt=I.P;return true;
}
void AHold::Free(FItem&I,const FVector&At,const FVector&V)
{
	auto*C=I.C.Get();if(!C)return;const FVector O=C->Bounds.Origin-C->GetComponentLocation();C->SetWorldLocation(At-O,false,nullptr,ETeleportType::TeleportPhysics);C->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);C->SetSimulatePhysics(true);C->SetPhysicsLinearVelocity(V);C->SetPhysicsAngularVelocityInRadians(FMath::VRand()*FMath::FRandRange(2.f,9.f));
}
FVector AHold::FireVelocity(const AJelly*K) const{const FVector D=FRotator(FMath::Clamp(K->View.Y+20.f,-60.f,84.f),K->View.X,0).Vector();return D*FMath::Lerp(700.f,1650.f,K->AimPower);}
void AHold::Fire(const FVector&V)
{
	while(Items.Num()&&!Items.Last().C.IsValid())Items.Pop();if(!Items.Num()||!J.IsValid())return;
	FItem I=Items.Pop();const FVector D=V.GetSafeNormal(),C=J->Com();const float R=50*J->Size;FVector At=C+D*(R+I.R+5);
	// never through a wall: if there is no room ahead, it stays in
	FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(Hold),false,J.Get());if(GetWorld()->SweepSingleByChannel(H,C,At,FQuat::Identity,ECC_Visibility,FCollisionShape::MakeSphere(I.R*.6f),Q)&&H.Distance<R*.75f){Items.Add(I);UGSound(this,TEXT("peel"),C,.3f,.6f);return;}
	if(H.bBlockingHit)At=C+D*H.Distance;Free(I,At,V+J->Vel()*.5f);FShot S;S.C=I.C;S.P=At;S.R=I.R;S.M=I.M;Shots.Add(S);Fired++;
	J->Kick(-V*FMath::Min(.5f,I.M/(25.f*J->Size*J->Size*J->Size))); // recoil is real, so a heavy shot straight down lifts you
	J->Emit(FJellyEvent::Launch,C+D*R*.8f,D,V.Size()*.7f);if(auto*G=AGoo::Get(GetWorld()))G->Burst(C+D*R,D,V.Size()*.35f,12,.4f,2.2f,J->Vel()*.3f);UGSound(this,TEXT("cork_pop"),At,.8f,FMath::Clamp(1.5f-I.R*.02f,.7f,1.5f));Cool=.5f;
}
void AHold::DropAll(){while(Items.Num()){auto I=Items.Pop();if(I.C.IsValid()&&J.IsValid())Free(I,J->Com()+J->Up()*(50*J->Size+I.R+6),FVector(0,0,80));}}
void AHold::Tick(float Dt)
{
	Super::Tick(Dt);Dt=FMath::Clamp(Dt,.002f,.033f);if(!J.IsValid())J=Cast<AJelly>(UGameplayStatics::GetPlayerPawn(this,0));if(!J.IsValid()||J->Body.NV==0)return;Cool-=Dt;
	Items.RemoveAll([](const FItem&i){return !i.C.IsValid();});Shots.RemoveAll([](const FShot&s){return !s.C.IsValid()||s.T>5;});
	const FVector C=J->Com(),V=J->Vel();const float R=50*J->Size;
	if(J->Essence==EEssence::Frost){}else if(J->In.Catch&&!J->In.Aim&&Cool<0&&Items.Num()<3)
	{
		TArray<FOverlapResult> Ov;FCollisionQueryParams Q(SCENE_QUERY_STAT(HoldFind),false,J.Get());GetWorld()->OverlapMultiByObjectType(Ov,C,FQuat::Identity,FCollisionObjectQueryParams(ECC_PhysicsBody),FCollisionShape::MakeSphere(R*2.3f),Q);
		UStaticMeshComponent*B=nullptr;float Best=1e9f;for(auto&o:Ov){auto*c=Cast<UStaticMeshComponent>(o.GetComponent());if(!CanHold(c,J->Size))continue;const FVector to=C-c->Bounds.Origin;const float d=to.Size();
			if(d>R*1.25f+Rad(c)*.7f){c->WakeRigidBody();c->AddImpulse(to/d*FMath::Clamp(520.f-(float)FVector::DotProduct(c->GetPhysicsLinearVelocity(),to/d),0.f,60.f)+FVector(0,0,8),NAME_None,true);continue;} // the gel reaches: small loose things creep towards it
			if(d<Best){Best=d;B=c;}}
		if(B&&Take(B))Cool=.35f;
	}
	// each thing hangs in the gel: pulled to its place by a soft spring, dragged by the moving gel, pushed off the skin, the eyes and the others
	const FVector Acc=((V-LastV)/Dt).GetClampedToMaxSize(4000);LastV=V;const float w=J->Body.Omega.z;const int n=Items.Num();const FVector F=FRotator(0,J->FaceYaw,0).Vector(),Rt=FVector(-F.Y,F.X,0);
	float Low=1e9f,Hi=-1e9f;for(int i=0;i<J->Body.NS;i++){Low=FMath::Min(Low,J->Body.X[i].z);Hi=FMath::Max(Hi,J->Body.X[i].z);}const float Flat=FMath::Clamp((Hi-Low)/(2*R),.12f,1.2f);
	for(int i=0;i<n;i++)
	{
		FItem&I=Items[i];auto*M=I.C.Get();I.Age+=Dt;const float a=n==1?0:UE_TWO_PI*i/n+.6f;const float o=n==1?0:FMath::Max(0.f,R*.93f-I.R)*.62f;
		const FVector Want=C-F*R*(n==1?.16f:.10f)+Rt*FMath::Cos(a)*o+FVector(0,0,(FMath::Sin(a)*o-(n==1?R*.06f:0)+FMath::Sin(I.Age*1.1f+i*2)*R*.035f)*Flat);
		I.V+=((Want-I.P)*95-(I.V-V)*8.5f)*Dt;I.P+=I.V*Dt;const FVector d=I.P-C;const float mx=FMath::Max(2.f,R*.98f-I.R*.8f),l=d.Size();if(l>mx&&I.Age>.25f){I.P=C+d/l*mx;const FVector u=d/l;const float vn=FVector::DotProduct(I.V-V,u);if(vn>0)I.V-=u*vn*1.4f;}
		for(int k=0;k<i;k++){FItem&K=Items[k];const FVector e=I.P-K.P;const float q=e.Size(),t=(I.R+K.R)*.82f;if(q<t&&q>.1f){const FVector p=e/q*(t-q)*.5f;I.P+=p;K.P-=p;}}
		I.Q=(FQuat(FVector(0,0,1),w*Dt)*FQuat(FVector(FMath::Sin(I.Age*.4f+i),FMath::Cos(I.Age*.33f),.3f).GetSafeNormal(),(.12f+FMath::Min(2.5f,Acc.Size()*.0007f))*Dt)*I.Q).GetNormalized();
		const FVector Off=I.Q.RotateVector(M->GetStaticMesh()->GetBounds().Origin*M->GetComponentScale());M->SetWorldLocationAndRotation(I.P-Off,I.Q,false,nullptr,ETeleportType::TeleportPhysics);
	}
	J->Body.P.Load=FMath::Min(1.f,Weight()/(25.f*FMath::Cube(J->Size)));
	// shots land on things that care
	for(auto&S:Shots){auto*M=S.C.Get();if(!M)continue;/* an earlier shot may have broken it */S.T+=Dt;const FVector P=M->Bounds.Origin,U=M->GetPhysicsLinearVelocity();TArray<FHitResult> Hs;FCollisionQueryParams Q(SCENE_QUERY_STAT(HoldShot),false,M->GetOwner());Q.AddIgnoredActor(J.Get());
		if(U.Size()>150){GetWorld()->SweepMultiByObjectType(Hs,S.P,P+U*Dt*1.5f,FQuat::Identity,FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllObjects),FCollisionShape::MakeSphere(S.R*1.05f),Q);for(auto&H:Hs){auto*Y=Cast<AYield>(H.GetActor());if(!Y||S.Hit.Contains(Y))continue;S.Hit.Add(Y);Landed++;Y->Struck(H.bStartPenetrating?P:H.ImpactPoint,U,U.Size()*FMath::Clamp(FMath::Sqrt(S.M/6.f),.5f,1.5f),false);if(H.GetComponent()&&!H.GetComponent()->IsSimulatingPhysics())Y->Load(P,U*S.M,Dt);}}
		S.P=P;}
}
static AHold*Hd(const UWorld*W){return AHold::Get(W);}
static FBotRead R1(TEXT("held"),[](const UWorld*W)->double{auto*H=Hd(W);return H?H->Items.Num():-1;});
static FBotRead R2(TEXT("fired"),[](const UWorld*W)->double{auto*H=Hd(W);return H?H->Fired:-1;});
static FBotRead R3(TEXT("shothits"),[](const UWorld*W)->double{auto*H=Hd(W);return H?H->Landed:-1;});
static FBotWord W1(TEXT("holdable"),[](UWorld*W,const TArray<FString>&){auto*H=Hd(W);if(!H)return;for(TActorIterator<AActor>It(W);It;++It){TArray<UStaticMeshComponent*> Cs;It->GetComponents(Cs);for(auto*C:Cs)if(C->IsSimulatingPhysics()&&C->GetStaticMesh())UE_LOG(LogUG,Display,TEXT("holdable %d r=%.0f m=%.1f %s %s"),H->CanHold(C,1),Rad(C),C->GetMass(),*C->GetStaticMesh()->GetName(),*C->Bounds.Origin.ToCompactString());}});
static FBotWord W2(TEXT("swallow"),[](UWorld*W,const TArray<FString>&A){auto*H=Hd(W);if(!H||!A.Num())return;for(TActorIterator<AUGProp>It(W);It;++It)if(It->Mesh->GetStaticMesh()&&It->Mesh->GetStaticMesh()->GetName().Contains(A[0])&&H->Take(It->Mesh)){UE_LOG(LogUG,Display,TEXT("bot: swallowed %s"),*It->Mesh->GetStaticMesh()->GetName());return;}UE_LOG(LogUG,Error,TEXT("bot: nothing called %s to swallow"),*A[0]);}); // looks only, never a gate
