#include "Wet.h"
#include "Pool.h"
#include "Goo.h"
#include "Underglass.h"
#include "Engine/TextureRenderTargetVolume.h"
#include "TextureResource.h"
#include "RenderingThread.h"
#include "RHICommandList.h"
#include "Engine/World.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Async/ParallelFor.h"
using namespace UGWet;
AWet* AWet::Get(const UWorld*W){for(TActorIterator<AWet>It(W);It;++It)return *It;return nullptr;}
AWet::AWet(){PrimaryActorTick.bCanEverTick=true;RootComponent=CreateDefaultSubobject<USceneComponent>("Root");Blobs=CreateDefaultSubobject<UInstancedStaticMeshComponent>("Blobs");Blobs->SetupAttachment(RootComponent);Blobs->SetCollisionEnabled(ECollisionEnabled::NoCollision);Blobs->NumCustomDataFloats=2;Blobs->SetCastShadow(false);}
void AWet::BeginPlay(){Super::BeginPlay();Blobs->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere")));Blobs->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Jelly/M_Water.M_Water")));A.SetNumZeroed(NX*NY*NZ*2);Clean.SetNumZeroed(NX*NY*NZ);Damp.SetNumZeroed(NX*NY*NZ);Tex=LoadObject<UTextureRenderTargetVolume>(nullptr,TEXT("/Game/Tex/RT_Wet.RT_Wet"));if(Tex)Tex->UpdateResourceImmediate(true);Upload();}
float AWet::At(const FVector&P)const
{
	const float x=(P.X-LoX)/SX*NX-.5f,y=(P.Y-LoY)/SY*NY-.5f,z=(P.Z-LoZ)/SZ*NZ-.5f;const int i=FMath::FloorToInt(x),j=FMath::FloorToInt(y),k=FMath::FloorToInt(z);if(i<0||j<0||k<0||i>=NX-1||j>=NY-1||k>=NZ-1||!A.Num())return 0;const float u=x-i,v=y-j,w=z-k;float r=0;
	for(int c=0;c<8;c++)r+=Damp[(i+(c&1))+NX*((j+((c>>1)&1))+NY*(k+(c>>2)))]*((c&1)?u:1-u)*(((c>>1)&1)?v:1-v)*((c>>2)?w:1-w);return r/65535.f;
}
template<class F> void AWet::Cells(const FVector&P,float R,F&&Fn)
{
	if(!Damp.Num())return;const FVector H(SX/NX,SY/NY,SZ/NZ);const FVector q((P.X-LoX)/H.X-.5,(P.Y-LoY)/H.Y-.5,(P.Z-LoZ)/H.Z-.5);const FVector r(FMath::Max(1.,R/H.X),FMath::Max(1.,R/H.Y),FMath::Max(1.,R/H.Z));
	for(int k=FMath::Max(0,(int)(q.Z-r.Z));k<=FMath::Min(NZ-1,(int)(q.Z+r.Z+1));k++)for(int j=FMath::Max(0,(int)(q.Y-r.Y));j<=FMath::Min(NY-1,(int)(q.Y+r.Y+1));j++)for(int i=FMath::Max(0,(int)(q.X-r.X));i<=FMath::Min(NX-1,(int)(q.X+r.X+1));i++){const float d=FVector((i-q.X)/r.X,(j-q.Y)/r.Y,(k-q.Z)/r.Z).Size();if(d<1)Fn(i+NX*(j+NY*k),1-d*d);}bDirty=true;
}
void AWet::Add(const FVector&P,float R,float Amt){Cells(P,R,[&](int c,float w){Damp[c]=(uint16)FMath::Min(65535.f,Damp[c]+Amt*65535.f*w);});}
void AWet::Wipe(const FVector&P,float R,float Amt){Cells(P,R,[&](int c,float w){Clean[c]=(uint8)FMath::Min(255.f,Clean[c]+Amt*255.f*w);});}
void AWet::Pour(const FVector&P,const FVector&V,float Rate,float S){Pours.Add({P,V,Rate,S});}
void AWet::Tick(float Dt)
{
	Super::Tick(Dt);const double t0=FPlatformTime::Seconds();Dt=FMath::Min(Dt,.05f);UWorld*W=GetWorld();
	for(int i=Pours.Num()-1;i>=0;i--){auto&p=Pours[i];p.Left-=Dt;p.Acc+=p.Rate*Dt;while(p.Acc>1&&Runs.Num()<420){p.Acc-=1;p.Born=true;Runs.Add({p.P+FMath::VRand()*12,p.V*FMath::FRandRange(.8f,1.15f)+FMath::VRand()*35,1});}
		// a one-frame pour (the can) is under one parcel above 120 fps: add the parts up or no water ever comes out
		if(p.Left<=0){if(!p.Born){Carry=FMath::Min(Carry+p.Acc,2.f);if(Carry>1&&Runs.Num()<420){Carry-=1;Runs.Add({p.P+FMath::VRand()*12,p.V*FMath::FRandRange(.8f,1.15f)+FMath::VRand()*35,1});}}Pours.RemoveAtSwap(i);}}
	// parcels of water: fall, hit, then creep downhill over whatever is there, wetting as they go
	FCollisionQueryParams Q(SCENE_QUERY_STAT(Wet),false,this);ParallelFor(Runs.Num(),[&](int32 i){auto&r=Runs[i];r.Age+=Dt;r.V.Z-=980*Dt;const FVector N=r.P+r.V*Dt;FHitResult H;if(W->LineTraceSingleByChannel(H,r.P,N-FVector(0,0,r.Air?0:4),ECC_GameTraceChannel1,Q)){const FVector n=H.ImpactNormal;r.P=H.ImpactPoint+n*2;const float vn=FVector::DotProduct(r.V,n);if(vn<0)r.V-=n*vn*(r.Air?1.18f:1.f);if(r.Air)r.V+=FVector(FMath::Sin(i*12.9f)*70,FMath::Cos(i*78.2f)*70,0)*FMath::Min(1.f,-vn/500.f);r.V*=FMath::Exp(-1.6f*Dt);r.Air=false;}else{r.P=N;r.Air=true;}},Runs.Num()<48);
	for(int i=Runs.Num()-1;i>=0;i--){auto&r=Runs[i];if(!r.Air){Add(r.P,95,Dt*2.4f*r.Vol);Wipe(r.P,95,Dt*r.Vol);r.Vol-=Dt*.22f;}if(r.Vol<.05f||r.Age>9||r.P.Z<LoZ-200||APool::Swallow(r.P,r.V))Runs.RemoveAtSwap(i);}
	{TArray<FTransform> T;T.Reserve(Runs.Num());for(int i=0;i<Runs.Num();i++){const auto&r=Runs[i];const float R=(7+9*FMath::Frac(i*.618f))*FMath::Pow(FMath::Clamp(r.Vol,.05f,1.f),.4f)*(r.Air?.62f:1.f);const float sp=r.V.Size();if(r.Air){const float st=FMath::Clamp(sp/700,0.f,1.2f);T.Add(FTransform(FRotationMatrix::MakeFromZ(sp>1?r.V/sp:FVector::UpVector).ToQuat(),r.P,FVector(1-.25f*st,1-.25f*st,1+st)*(R/50)));}else T.Add(FTransform(FRotationMatrix::MakeFromXZ(sp>1?r.V/sp:FVector::ForwardVector,FVector::UpVector).ToQuat(),r.P,FVector(1.7f+FMath::Min(1.f,sp/300),1.6f,.34f)*(R/50)));}
	const int h=Blobs->GetInstanceCount();if(T.Num()==h&&h)Blobs->BatchUpdateInstancesTransforms(0,T,true,false,true);else{if(h)Blobs->ClearInstances();if(T.Num())Blobs->AddInstances(T,false,true);}for(int i=0;i<T.Num();i++){const float D[2]={(float)T[i].GetScale3D().Z*50,.5f};Blobs->SetCustomData(i,MakeArrayView(D,2),false);}if(T.Num())Blobs->MarkRenderStateDirty();}
	// soak downward and dry, four slices a frame so the cost stays flat
	for(int s=0;s<4;s++){const int k=Slice;Slice=(Slice+1)%NZ;for(int c=0,n=NX*NY,o=k*n;c<n;c++){uint16&d=Damp[o+c];if(!d)continue;if(k>0&&d>9000){uint16&b=Damp[o+c-n];const int m=FMath::Min<int>(d/14,65535-b);if(b<d){b+=m/2;d-=m/2;}}d=d>26?d-FMath::Max<int>(26,d/900):0;bDirty=true;}}
	Acc+=Dt;if(bDirty&&Acc>.06f){Acc=0;bDirty=false;Upload();}Ms=(FPlatformTime::Seconds()-t0)*1000;
}
void AWet::Upload()
{
	if(!Tex)return;for(int32 i=0;i<Damp.Num();i++){A[i*2]=Damp[i]>>8;A[i*2+1]=Clean[i];}auto*R=Tex->GameThread_GetRenderTargetResource();if(!R)return;TArray<uint8> C=A;
	ENQUEUE_RENDER_COMMAND(UGWet)([R,C=MoveTemp(C)](FRHICommandListImmediate&L){FRHITexture*T=R->GetRenderTargetTexture();if(!T)return;L.Transition(FRHITransitionInfo(T,ERHIAccess::Unknown,ERHIAccess::CopyDest));const FUpdateTextureRegion3D Rg(0,0,0,0,0,0,NX,NY,NZ);L.UpdateTexture3D(T,0,Rg,NX*2,NX*NY*2,C.GetData());L.Transition(FRHITransitionInfo(T,ERHIAccess::CopyDest,ERHIAccess::SRVMask));});
}
