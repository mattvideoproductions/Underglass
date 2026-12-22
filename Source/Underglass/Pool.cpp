#include "Pool.h"
#include "Jelly.h"
#include "Wet.h"
#include "Goo.h"
#include "Bot.h"
#include "Sound_.h"
#include "Story.h"
#include "EngineUtils.h"
#include "ProceduralMeshComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/World.h"
#include "Engine/StaticMesh.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/OverlapResult.h"
#include "Materials/MaterialInterface.h"
APool::APool(){PrimaryActorTick.bCanEverTick=true;PrimaryActorTick.TickGroup=TG_PostPhysics;RootComponent=CreateDefaultSubobject<USceneComponent>("Root");}
void APool::Set(const FVector&P,float In,float Out,float Up_,float OutLow){C=P;SetActorLocation(P);Depth=FMath::Clamp(Up_/170.f,.3f,1.f);R0=In;R1=Out;RL=OutLow;Rise=Up_;Cell=2.06f*R1/(N-1);Hh.Init(0,N*N);Vv.Init(0,N*N);Bd.Init(0,N*N);Bp.Init(0,N*N);Ok.Init(0,N*N);}
static TArray<TWeakObjectPtr<APool>> AllPools;
void APool::BeginPlay(){Super::BeginPlay();AllPools.Add(this);}
void APool::EndPlay(const EEndPlayReason::Type R){AllPools.Remove(this);Super::EndPlay(R);}
bool APool::Swallow(const FVector&P,const FVector&V){if(V.Z>=0)return false;for(auto&w:AllPools)if(auto*L=w.Get()){if(L->Fill<.05f||!L->Hh.Num()||FVector::Dist2D(P,L->C)>L->Rad()||FMath::Abs(P.Z-L->Lvl())>170)continue;if(P.Z<L->Surface(FVector2D(P))+3){L->Stir(P,FMath::Max(L->Cell*1.3f,20.f),FMath::Min(150.f,-(float)V.Z*.22f)*L->Depth);return true;}}return false;}
float APool::Lvl() const{return C.Z+Rise*FMath::Pow(Fill,.6f);}
float APool::Rad() const{return FMath::Lerp(RL,R1,FMath::Pow(Fill,.6f));}
bool APool::Inside(const FVector&P,float R) const{const float d=FVector::Dist2D(P,C);return Fill>.05f&&d<Rad()+R*.3f&&d>R0-R&&P.Z-R<Lvl()+60&&P.Z>C.Z-320;}
float APool::Surface(const FVector2D&P) const
{
	const float x=FMath::Clamp((float)(P.X-C.X)/Cell+(N-1)*.5f,0.f,N-1.01f),y=FMath::Clamp((float)(P.Y-C.Y)/Cell+(N-1)*.5f,0.f,N-1.01f);const int i=(int)x,j=(int)y;const float u=x-i,v=y-j;const int k=j*N+i;
	return Lvl()+FMath::Lerp(FMath::Lerp(Hh[k],Hh[k+1],u),FMath::Lerp(Hh[k+N],Hh[k+N+1],u),v);
}
void APool::Stir(const FVector&P,float R,float Speed)
{
	const float bx=(float)(P.X-C.X)/Cell+(N-1)*.5f,by=(float)(P.Y-C.Y)/Cell+(N-1)*.5f,bw=2.2f*R/Cell+1;for(int j=FMath::Max(0,(int)(by-bw));j<=FMath::Min(N-1,(int)(by+bw));j++)for(int i=FMath::Max(0,(int)(bx-bw));i<=FMath::Min(N-1,(int)(bx+bw));i++){const float d=FVector2D(C.X+(i-(N-1)*.5f)*Cell-P.X,C.Y+(j-(N-1)*.5f)*Cell-P.Y).Size()/R;if(d<2.2f)Vv[j*N+i]+=Speed*(FMath::Exp(-d*d*2.2f)*-1.f+.42f*FMath::Exp(-FMath::Square(d-1.3f)*6));}
}
void APool::Bodies(float Dt)
{
	auto*J=Cast<AJelly>(UGameplayStatics::GetPlayerPawn(this,0));Bp=Bd;FMemory::Memzero(Bd.GetData(),N*N*4);
	auto Press=[&](const FVector&P,float R){const int i0=FMath::Max(0,(int)((P.X-R-C.X)/Cell+(N-1)*.5f)),i1=FMath::Min(N-1,1+(int)((P.X+R-C.X)/Cell+(N-1)*.5f)),j0=FMath::Max(0,(int)((P.Y-R-C.Y)/Cell+(N-1)*.5f)),j1=FMath::Min(N-1,1+(int)((P.Y+R-C.Y)/Cell+(N-1)*.5f));
		for(int j=j0;j<=j1;j++)for(int i=i0;i<=i1;i++){const float r2=FMath::Square(C.X+(i-(N-1)*.5f)*Cell-P.X)+FMath::Square(C.Y+(j-(N-1)*.5f)*Cell-P.Y);if(r2>=R*R)continue;const float h=FMath::Sqrt(R*R-r2),top=FMath::Min((float)P.Z+h,Lvl()+Hh[j*N+i]);Bd[j*N+i]+=FMath::Max(0.f,top-((float)P.Z-h));}};
	if(J&&J->Body.NV)
	{
		const FVector P=J->Com(),V=J->Vel();const float R=50*J->Size;if(Inside(P,R))
		{
			const float Ws=Surface(FVector2D(P)),Sub=FMath::Clamp((Ws-((float)P.Z-R))/(2*R),0.f,1.f);
			if(PipIn<.04f&&Sub>=.04f&&V.Z<-140){const float Sp=FMath::Min(1500.f,(float)-V.Z);Stir(P,R*1.15f,Sp*1.1f);Splashes++;if(C.X<-5000)if(auto*Sd=AStory::Get(GetWorld()))Sd->Dive(P);UGSound(this,Sp>800?TEXT("cannonball"):TEXT("splat_soft"),P,FMath::Clamp(Sp/800,.35f,1.4f));if(auto*W=AWet::Get(GetWorld()))for(int k=0;k<9;k++){const float q=k*UE_TWO_PI/9+Clock;W->Pour(FVector(P.X+R*FMath::Cos(q),P.Y+R*FMath::Sin(q),Ws+8),FVector(FMath::Cos(q)*Sp*.32f,FMath::Sin(q)*Sp*.32f,Sp*(.45f+.12f*(k%3))),14+18*Depth,FMath::Clamp(Sp/2600,.08f,.4f));}}
			// lift and drag: a jelly is a shade lighter than water
			const FVector Dv=FVector(0,0,980*1.55f*Sub*Dt)-V*FMath::Min(.5f,Sub*1.5f*Dt);J->Body.Impulse(Gel::V3((float)Dv.X,(float)Dv.Y,(float)Dv.Z));PipIn=Sub;Press(P,R*.96f);
			// thirsty: water plumps a small Pip up, though dew is what makes a big one
			if(Sub>.12f&&J->SizeGoal<Sip){J->SizeGoal=FMath::Min(Sip,J->SizeGoal+Dt*.075f);if((SipT-=Dt)<0){SipT=.55f;UGSound(this,FString::Printf(TEXT("dew_%d"),FMath::RandRange(1,4)),P,.5f,.8f);if(auto*G=AGoo::Get(GetWorld()))G->Burst(FVector(P.X,P.Y,Ws+6),FVector::UpVector,130,4,.3f,1.2f,FVector::ZeroVector);}if(auto*S=AStory::Get(GetWorld()))if(S->SayT<=0)S->Note(TEXT("sip"),TEXT("Slurrrp! I can just drink this? Free Pip!"));}
			// a kick off the water gets you out of it
			HopT-=Dt;if(Sub>.15f&&J->In.Jump&&HopT<0){HopT=.7f;J->Kick(FVector(0,0,FMath::Max(0.,520-V.Z))+FRotator(0,J->View.X,0).RotateVector(FVector(J->In.Move.Y,J->In.Move.X,0))*160);Stir(P,R,300);UGSound(this,"splat_soft",P,.7f);}
			const float Wade=(float)V.Size2D();if(Sub>.1f&&Wade>140&&(Quiet-=Dt)<0){Quiet=FMath::Lerp(.42f,.16f,FMath::Min(1.f,Wade/700));UGSound(this,"splat_soft",P,FMath::Min(.5f,Wade/1400));if(auto*W=AWet::Get(GetWorld()))W->Pour(P+V.GetSafeNormal2D()*R+FVector(0,0,Ws-P.Z+6),V*.35f+FVector(0,0,190),8+12*Depth,.1f);}
		}
		else PipIn=0;
	}
	if((LookT-=Dt)<0){LookT=.4f;Things.Reset();TArray<FOverlapResult> O;FCollisionQueryParams Q(SCENE_QUERY_STAT(Pool),false,this);GetWorld()->OverlapMultiByObjectType(O,FVector(C.X,C.Y,Lvl()),FQuat::Identity,FCollisionObjectQueryParams(ECC_PhysicsBody),FCollisionShape::MakeBox(FVector(R1,R1,170)),Q);for(auto&o:O)if(auto*P=o.GetComponent())if(P->IsSimulatingPhysics()&&Things.Num()<14)Things.Add({P});}
	for(auto&t:Things)if(auto*P=t.P.Get()){const FVector B=P->Bounds.Origin;const float R=FMath::Min((float)P->Bounds.BoxExtent.GetMin()*1.15f,150.f);if(!P->IsSimulatingPhysics()||!Inside(B,R))continue;const float Ws=Surface(FVector2D(B)),Sub=FMath::Clamp((Ws-((float)B.Z-R))/(2*R),0.f,1.f);if(Sub<=0)continue;const FVector V=P->GetPhysicsLinearVelocity();
		const bool Boat=P->GetOwner()&&P->GetOwner()->ActorHasTag("Floats");const auto*Sm=Cast<UStaticMeshComponent>(P);const FString Mn=Sm&&Sm->GetStaticMesh()?Sm->GetStaticMesh()->GetName():FString();const float Dens=Boat?.32f:Mn.Contains("Cork")||Mn.Contains("Leaf")||Mn.Contains("Petal")?.42f:Mn.Contains("Marble")||Mn.Contains("Pebble")||Mn.Contains("Nut")||Mn.Contains("Screw")?2.4f:.75f;const float gx=(Surface(FVector2D(B)+FVector2D(Cell,0))-Surface(FVector2D(B)-FVector2D(Cell,0)))/(2*Cell),gy=(Surface(FVector2D(B)+FVector2D(0,Cell))-Surface(FVector2D(B)-FVector2D(0,Cell)))/(2*Cell);
		P->WakeAllRigidBodies();P->AddForce(FVector(-gx*600,-gy*600,980*Sub/Dens)-V*2.2f*Sub,NAME_None,true);P->AddTorqueInRadians(-P->GetPhysicsAngularVelocityInRadians()*1.6f*Sub+FVector::CrossProduct(P->GetUpVector(),FVector(-gx,-gy,1).GetSafeNormal())*(Boat?14.f:0.f),NAME_None,true);Press(B,R);}
	// what the bodies push aside has to go somewhere
	for(int j=1;j<N-1;j++)for(int i=1;i<N-1;i++){const int k=j*N+i;const float d=(Bd[k]-Bp[k])*.30f;if(d!=0){Hh[k]+=d*.2f;for(int q:{k-1,k+1,k-N,k+N})if(Ok[q])Hh[q]+=d*.2f;}}
}
void APool::Step(float Dt)
{
	const float K=FMath::Min(.24f,FMath::Square(430.f/Cell)*Dt*Dt)/(Dt*Dt);double Sum=0;int Cnt=0;
	for(int j=1;j<N-1;j++)for(int i=1;i<N-1;i++){const int k=j*N+i;if(!Ok[k])continue;const float h=Hh[k];float a=0;a+=Ok[k-1]?Hh[k-1]-h:0;a+=Ok[k+1]?Hh[k+1]-h:0;a+=Ok[k-N]?Hh[k-N]-h:0;a+=Ok[k+N]?Hh[k+N]-h:0;Vv[k]+=a*K*Dt;}
	const float Dm=FMath::Exp(-.75f*Dt);Peak=0;for(int k=0;k<N*N;k++)if(Ok[k]){Vv[k]*=Dm;Hh[k]=FMath::Clamp(Hh[k]+Vv[k]*Dt,-95.f*Depth,130.f*Depth);if(!FMath::IsFinite(Hh[k]))Hh[k]=Vv[k]=0;Sum+=Hh[k];Cnt++;Peak=FMath::Max(Peak,FMath::Abs(Hh[k]));}
	const float M=Cnt?(float)(Sum/Cnt):0;for(int k=0;k<N*N;k++)if(Ok[k])Hh[k]-=M; // no water made or lost
}
void APool::Draw()
{
	const int R=30,S=96;const float t=Clock;if(!Skin){Skin=NewObject<UProceduralMeshComponent>(this);Skin->SetupAttachment(RootComponent);Skin->SetUsingAbsoluteLocation(true);Skin->SetCastShadow(false);Skin->SetTranslucentSortPriority(-5);Skin->SetCollisionEnabled(ECollisionEnabled::NoCollision);Skin->RegisterComponent();Skin->SetWorldLocation(FVector::ZeroVector);TArray<int32>I;for(int r=0;r<R-1;r++)for(int a=0;a<S;a++){const int p=r*(S+1)+a,q=p+S+1;I.Append({p,p+1,q,q,p+1,q+1});}
		TArray<FVector>Z;Z.Init(FVector::ZeroVector,R*(S+1));TArray<FVector2D>U;U.Init(FVector2D::ZeroVector,R*(S+1));TArray<FLinearColor>Co;Co.Init(FLinearColor::White,R*(S+1));Skin->CreateMeshSection_LinearColor(0,Z,I,Z,U,Co,TArray<FProcMeshTangent>(),false);Skin->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Jelly/M_Pool.M_Pool")));}
	auto H=[&](float x,float y){return Surface(FVector2D(x,y))+1.5f*FMath::Sin(x*.021f+t*2.3f)*FMath::Cos(y*.026f-t*1.9f)+.8f*FMath::Sin((x+y)*.05f-t*3.7f);};
	TArray<FVector>V,Nn;V.Reserve(R*(S+1));Nn.Reserve(R*(S+1));const float Ro=Rad(),Ri=FMath::Min(R0,Ro*.9f);for(int r=0;r<R;r++){const float rr=FMath::Lerp(Ri,Ro,r/(R-1.f));for(int a=0;a<=S;a++){const float q=a*UE_TWO_PI/S,x=C.X+rr*FMath::Cos(q),y=C.Y+rr*FMath::Sin(q),h=H(x,y);V.Add(FVector(x,y,h));Nn.Add(FVector(h-H(x+16,y),h-H(x,y+16),16).GetSafeNormal());}}
	Skin->UpdateMeshSection_LinearColor(0,V,Nn,TArray<FVector2D>(),TArray<FLinearColor>(),TArray<FProcMeshTangent>());
}
void APool::Tick(float Dt)
{
	Super::Tick(Dt);if(Fill<=.02f||!Hh.Num()){if(Skin)Skin->SetVisibility(false);return;}FVector Eye=C;if(auto*Pc=GetWorld()->GetFirstPlayerController()){FRotator r;Pc->GetPlayerViewPoint(Eye,r);}const bool Near=FVector::Dist(Eye,C)<R1*7+2500;if(Skin)Skin->SetVisibility(Near);if(!Near)return;
	Dt=FMath::Min(Dt,.05f);Clock+=Dt;if(FMath::Abs(OkR-Rad())>Cell*.5f){OkR=Rad();for(int j=0;j<N;j++)for(int i=0;i<N;i++){const float d=FVector2D((i-(N-1)*.5f)*Cell,(j-(N-1)*.5f)*Cell).Size();Ok[j*N+i]=i>0&&j>0&&i<N-1&&j<N-1&&d<OkR&&(R0<=0||d>R0*.8f);}}
	Bodies(Dt);Wading=PipIn>.1f?Wading+Dt:0;Acc+=Dt;int n=0;while(Acc>1/90.f&&n++<5){Step(1/90.f);Acc-=1/90.f;}if(n>5)Acc=0;Draw();
}
static FBotRead PlR1(TEXT("splashes"),[](const UWorld*W)->double{int n=0;for(TActorIterator<APool>It(W);It;++It)n+=It->Splashes;return n;});
static FBotRead PlR2(TEXT("waves"),[](const UWorld*W)->double{double p=0;for(TActorIterator<APool>It(W);It;++It)if(It->Fill>.02f)p=FMath::Max(p,(double)It->Peak);return p;});
