#include "Voice_.h"
#include "Friends.h"
#include "Underglass.h"
#include "Jelly.h"
#include "Living.h"
#include "Critter.h"
#include "Small.h"
#include "Story.h"
#include "Wet.h"
#include "UGHud.h"
#include "Bot.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Components/StaticMeshComponent.h"
#include "Components/AudioComponent.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

// one synthesiser for the process: built before it is needed, never freed, so the audio thread cannot lose it
static Vox::Engine& VoxEngine()
{
	static Vox::Engine* E=nullptr;
	if(!E){E=new Vox::Engine;TArray<uint8> D;if(FFileHelper::LoadFileToArray(D,*(FPaths::ProjectContentDir()/TEXT("Audio/wave2_bank.bin")),FILEREAD_Silent))E->LoadBank(D.GetData(),D.Num());else UE_LOG(LogUG,Warning,TEXT("sound: no grain bank; splats use synthesis only"));E->SetGain(Vox::MixGain);}
	return *E;
}
UUGVoiceSynth::UUGVoiceSynth(const FObjectInitializer&O):Super(O){NumChannels=2;bAllowSpatialization=false;bAutoActivate=false;}
bool UUGVoiceSynth::Init(int32&SampleRate){SampleRate=Vox::Rate;NumChannels=2;VoxEngine();return true;}
int32 UUGVoiceSynth::OnGenerateAudio(float*Out,int32 Num){VoxEngine().Render(Out,Num/2);return Num;}

// ---------------------------------------------------------------- what is that made of
static int MatOfName(const FString&N)
{
	struct K{const TCHAR*S;Vox::Mat M;};
	static const K Table[]={{TEXT("Marble"),Vox::Glass},{TEXT("SeedPacket"),Vox::Paper},{TEXT("Cork"),Vox::Cork},{TEXT("Watering"),Vox::Tin},{TEXT("Lantern"),Vox::Tin},{TEXT("Thimble"),Vox::Tin},{TEXT("Tin"),Vox::Tin},
		{TEXT("Teacup"),Vox::Ceramic},{TEXT("Saucer"),Vox::Ceramic},{TEXT("China"),Vox::Ceramic},{TEXT("Tile"),Vox::Ceramic},{TEXT("Glass"),Vox::Glass},{TEXT("Cloche"),Vox::Glass},{TEXT("Jar"),Vox::Glass},{TEXT("Spectacles"),Vox::Glass},{TEXT("Pane"),Vox::Glass},
		{TEXT("Mushroom"),Vox::Fungus},{TEXT("Moss"),Vox::Moss},{TEXT("Clover"),Vox::Moss},{TEXT("Soil"),Vox::Soil},{TEXT("Leaf"),Vox::Leaf},{TEXT("Ivy"),Vox::Leaf},{TEXT("Fern"),Vox::Leaf},{TEXT("Grass"),Vox::Leaf},{TEXT("Petal"),Vox::Leaf},{TEXT("Berry"),Vox::Fungus},
		{TEXT("Book"),Vox::Paper},{TEXT("Paper"),Vox::Paper},{TEXT("Card"),Vox::Paper},{TEXT("Matchbox"),Vox::Paper},
		{TEXT("Pot"),Vox::Clay},{TEXT("Brick"),Vox::Clay},{TEXT("Terracotta"),Vox::Clay},{TEXT("Pebble"),Vox::Stone},{TEXT("Stone"),Vox::Stone},{TEXT("Fountain"),Vox::Stone},{TEXT("Floor"),Vox::Stone},{TEXT("Wall"),Vox::Stone},{TEXT("Perlite"),Vox::Stone},
		{TEXT("Nail"),Vox::Brass},{TEXT("Screw"),Vox::Brass},{TEXT("HexNut"),Vox::Brass},{TEXT("Trowel"),Vox::Brass},{TEXT("Secateurs"),Vox::Brass},{TEXT("Valve"),Vox::Brass},{TEXT("Pipe"),Vox::Brass},{TEXT("Coin"),Vox::Brass},{TEXT("Watch"),Vox::Brass},{TEXT("Bell"),Vox::Brass}};
	for(const K&k:Table)if(N.Contains(k.S,ESearchCase::CaseSensitive))return k.M;return -1;
}
static int MatOfStuff(FName S){const int M=Vox::MatFromName(TCHAR_TO_ANSI(*S.ToString().ToLower()));return M<0?Vox::Wood:M;}
static int MatOf(const UPrimitiveComponent*C)
{
	if(!C)return Vox::Wood;const AActor*A=C->GetOwner();
	if(Cast<ALeaf>(A))return Vox::Leaf;if(Cast<AMushroom>(A))return Vox::Fungus;if(Cast<ACritter>(A))return Vox::Chitin;if(Cast<AStandpipe>(A))return Vox::Brass;
	if(auto*Sm=Cast<UStaticMeshComponent>(C))if(UStaticMesh*M=Sm->GetStaticMesh()){const int k=MatOfName(M->GetName());if(k>=0)return k;}
	if(auto*P=Cast<AUGProp>(A))return MatOfStuff(P->Stuff);
	return C->ComponentHasTag("Glass")?Vox::Glass:Vox::Wood;
}
static float SizeOf(const UPrimitiveComponent*C){return C?FMath::Clamp((float)C->Bounds.SphereRadius,6.f,600.f):400.f;}

// ---------------------------------------------------------------- life
bool UUGVoice::ShouldCreateSubsystem(UObject*O) const{const UWorld*W=Cast<UWorld>(O);return W&&W->IsGameWorld()&&Super::ShouldCreateSubsystem(O);}
void UUGVoice::Prepare(){VoxEngine();}
void UUGVoice::Deinitialize()
{
	Save();if(CostN)UE_LOG(LogUG,Display,TEXT("sound: game thread %.3f ms mean over %d ticks, %d sounds, %d missing"),CostSum/CostN*1000,CostN,Hits,Missing);
	if(IsValid(Synth))Synth->Stop();Super::Deinitialize();
}
void UUGVoice::Start()
{
	bBound=true;bLog=UBot::Active()||FParse::Param(FCommandLine::Get(),TEXT("UGSoundLog"));VoxEngine();
	if(GEngine&&GEngine->UseSound()&&GetWorld()->GetAudioDeviceRaw())
	{
		Holder=GetWorld()->SpawnActor<AActor>();Synth=NewObject<UUGVoiceSynth>(Holder);Synth->RegisterComponent();Synth->Start();UE_LOG(LogUG,Display,TEXT("sound: synthesiser running on the audio device"));
	}
	else UE_LOG(LogUG,Display,TEXT("sound: no audio device; events are logged only"));
}
void UUGVoice::Send(const Vox::Cmd&C)
{
	if(Synth||bProbe)VoxEngine().Push(C);
	if(bLog&&Lines.Num()<600000){char B[512];Vox::FormatCmd(C,T,B,sizeof(B));Lines.Add(UTF8_TO_TCHAR(B));}
}
void UUGVoice::Mark(bool bStart){Lines.Add(FString::Printf(TEXT("%.4f mark %s"),T,bStart?TEXT("start"):TEXT("stop")));if(!bStart)Save();}
void UUGVoice::Save()
{
	if(!bLog||!Lines.Num())return;FString F;if(!FParse::Value(FCommandLine::Get(),TEXT("-UGBot="),F))F=TEXT("play");
	FFileHelper::SaveStringArrayToFile(Lines,*(FPaths::ProjectSavedDir()/TEXT("UG")/FPaths::GetBaseFilename(F)/TEXT("sound.log")));
}

void UUGVoice::Report() const
{
	const Vox::Stats S=VoxEngine().GetStats();
	UE_LOG(LogUG,Display,TEXT("bot: ok sound %d events, %d missing, game thread %.3f ms mean, %.2f worst"),Hits,Missing,CostN?CostSum/CostN*1000:0.0,Worst*1000);
	if(ProbeSec>0)UE_LOG(LogUG,Display,TEXT("bot: ok sound wrapper OnGenerateAudio %.1f s of audio, %.3f ms per 10 ms, peak %.2f, peak voices %d, dropped %u"),ProbeSec,ProbeMs/(ProbeSec*100),ProbePeak,S.Peak,S.Dropped);
}
// ---------------------------------------------------------------- the three doors (UGSound, UGContact, UGVoiceLoop)
void UUGVoice::Family(const UObject*Ctx,const FString&Fam,const FVector&P,float Vol,float Pitch)
{
	FString F=Fam;const AActor*A=Cast<AActor>(Ctx);
	if(F=="ui_move"&&Cast<AWatch>(A)){F="watch_tick";Pitch=1;}           // the watch borrowed a menu blip
	if(F=="leaf_brush"&&Cast<AWeb>(A))return;                             // silk is plucked, watched below
	if(F=="thud_metal"&&A&&A->IsA<ACan>())F="thud_tin";
	// the names other code asks for, as the table spells them: an FName may arrive as "thud_Metal", and some callers use old sample names
	F.ToLowerInline();float Hard=1;
	if(F=="frost_clink"){F="thud_ice";Hard=2;}else if(F=="splat_soft"){F="splat";Hard=0;}else if(F=="ui_back"){F="ui_move";Pitch*=.8f;}else if(F=="dew")F="dew_1";
	if(Vox::FamilyId(TCHAR_TO_ANSI(*F))<0){if(F.StartsWith(TEXT("break_")))F="break_wood";else if(F.Len()>2&&F[F.Len()-2]=='_'&&FChar::IsDigit(F[F.Len()-1]))F.LeftChopInline(2);}
	if(F=="peel"){if(T-PeelT<.12f)return;PeelT=T;} // wringing out asks every few frames: eight a second is a patter, thirty is a buzz
	const int Id=Vox::FamilyId(TCHAR_TO_ANSI(*F));
	if(Id<0){if(F!=TEXT("bee_buzz")&&!Unknown.Contains(F)){Unknown.Add(F);Missing++;UE_LOG(LogUG,Warning,TEXT("sound: missing family %s"),*F);}return;}
	if(Vox::FamilyLoops(Id)){Loop(F,A?A->GetUniqueID():0,P,Vol,Pitch,100,NAME_None);return;}
	FPend E;E.Fam=Id;E.P=P;E.S=Vol;E.Hard=Hard;E.Pitch=Pitch;E.Who=A;E.Key=A?A->GetUniqueID():GetTypeHash(F);
	int32 Under=INDEX_NONE;if(F.FindChar('_',Under)){const int M=Vox::MatFromName(TCHAR_TO_ANSI(*F.Mid(Under+1)));if(M>=0)E.Mat=M;}
	if(A)if(auto*Sm=Cast<UStaticMeshComponent>(A->GetRootComponent())){E.Size=SizeOf(Sm);if(F.EndsWith(TEXT("_metal")))E.Mat=MatOf(Sm);}
	// UGSound callers pitch by mass; the model already tunes by size
	if(F.StartsWith(TEXT("thud_")))E.Pitch=1;
	Pend.Add(E);
}
void UUGVoice::Contact(const UObject*Ctx,FName Stuff,const FVector&P,float Speed,float Mass,float SizeUU,bool bSoft)
{
	FPend E;E.Mat=MatOfStuff(Stuff);E.Fam=Vox::FamilyId(TCHAR_TO_ANSI(*(FString(TEXT("thud_"))+ANSI_TO_TCHAR(Vox::MatName(E.Mat)))));if(E.Fam<0)return;
	E.P=P;E.S=FMath::Clamp(Speed/450.f,.03f,1.6f)*FMath::Clamp(FMath::Pow(FMath::Max(.5f,Mass)/20.f,.2f),.6f,1.5f);E.Size=SizeUU;E.Hard=bSoft?.3f:1;E.Detail=true;E.Who=Cast<AActor>(Ctx);E.Key=Ctx?Ctx->GetUniqueID():GetTypeHash(Stuff);Pend.Add(E);
}
void UUGVoice::Loop(const FString&Fam,uint32 Key,const FVector&P,float Level,float Rate,float SizeUU,FName Stuff)
{
	const int Id=Vox::FamilyId(TCHAR_TO_ANSI(*Fam));if(Id<0){if(!Unknown.Contains(Fam)){Unknown.Add(Fam);Missing++;UE_LOG(LogUG,Warning,TEXT("sound: missing family %s"),*Fam);}return;}
	if(FVector::DistSquared(P,Ear)>FMath::Square(4500.f))return;
	Vox::Cmd C;C.Type=Vox::CmdLoop;C.Fam=Id;C.Mat=Stuff.IsNone()?Vox::Wood:MatOfStuff(Stuff);C.Key=Key?Key:1;
	const float V[11]={(float)P.X,(float)P.Y,(float)P.Z,Level,SizeUU,0,0,0,1,Rate,1};for(int i=0;i<11;i++)C.P[i]=V[i];Send(C);
}
float UUGVoice::WetAt(const FVector&P) const{if(auto*W=AWet::Get(GetWorld()))return FMath::Clamp(W->At(P)*1.8f,0.f,1.f);return 0;}
float UUGVoice::Blocked(const FVector&P,const AActor*Who) const
{
	FCollisionQueryParams Q(SCENE_QUERY_STAT(Voice),false,J.Get());if(Who)Q.AddIgnoredActor(Who);FHitResult H;const FVector D=P-Ear;const float L=D.Size();if(L<120)return 0;
	return GetWorld()->LineTraceSingleByChannel(H,Ear,P-D/L*60,ECC_Visibility,Q)?.75f:0.f;
}
void UUGVoice::Flush()
{
	int32 Sent=0;
	// hear only what can be heard, loudest first, and no more than an ear can separate (about 30 weak blows a second)
	Pend.RemoveAll([&](const FPend&E){return FVector::DistSquared(E.P,Ear)>FMath::Square(4300.f);});
	auto Loudness=[&](const FPend&E){return (E.Detail?E.S:E.S+2.f)/FMath::Max(300.f,(float)FVector::Dist(E.P,Ear));};Pend.StableSort([&](const FPend&A,const FPend&B){return Loudness(A)>Loudness(B);});
	Budget=FMath::Min(8.f,Budget+30.f*GetWorld()->GetDeltaSeconds());
	for(int i=0;i<Pend.Num();i++)
	{
		const FPend&E=Pend[i];
		// a family thud that is the same blow as a measured contact is dropped: the measured one knows more
		if(!E.Detail&&FCStringAnsi::Strncmp(Vox::FamilyName(E.Fam),"thud_",5)==0){bool Dup=false;for(const FPend&O:Pend)if(O.Detail&&FVector::DistSquared(O.P,E.P)<1600){Dup=true;break;}if(Dup)continue;}
		if(++Sent>16)break;
		if(E.Detail&&E.S<.5f){if(Budget<1)continue;Budget-=1;}
		Vox::Cmd C;C.Type=Vox::CmdHit;C.Fam=E.Fam;C.Mat=E.Mat;C.Key=E.Key;
		const float Wet=E.Wet>=0?E.Wet:WetAt(E.P);const float V[11]={(float)E.P.X,(float)E.P.Y,(float)E.P.Z,E.S,E.Size,Wet,0,Blocked(E.P,E.Who.Get()),E.Pitch,1,E.Hard};for(int k=0;k<11;k++)C.P[k]=V[k];
		Send(C);Hits++;
	}
	Pend.Reset();
}

// ---------------------------------------------------------------- physics hits
void UUGVoice::Scan()
{
	ByName.Reset();Props.Reset();
	for(TActorIterator<AUGProp>It(GetWorld());It;++It)
	{
		AUGProp*A=*It;if(!A->Mesh)continue;FProp p;p.A=A;p.Mat=MatOf(A->Mesh);p.Size=SizeOf(A->Mesh);p.Marble=A->Mesh->GetStaticMesh()&&A->Mesh->GetStaticMesh()->GetName().Contains(TEXT("Marble"));ByName.Add(A->GetName(),Props.Add(p));
		if(!A->bFixed&&!A->Mesh->OnComponentHit.IsAlreadyBound(this,&UUGVoice::OnHit)){A->Mesh->OnComponentHit.AddDynamic(this,&UUGVoice::OnHit);A->OnBroke.AddUObject(this,&UUGVoice::OnBroke);}
	}
	// other simulating things (other lanes' parts) ring too
	for(TActorIterator<AActor>It(GetWorld());It;++It){if(It->IsA<AUGProp>())continue;if(auto*Sm=Cast<UStaticMeshComponent>(It->GetRootComponent()))if(Sm->IsSimulatingPhysics()&&!Sm->OnComponentHit.IsAlreadyBound(this,&UUGVoice::OnHit)){Sm->SetNotifyRigidBodyCollision(true);Sm->OnComponentHit.AddDynamic(this,&UUGVoice::OnHit);}}
	TSet<AActor*> Have;for(auto&M:Movers)if(M.A.IsValid())Have.Add(M.A.Get());
	for(TActorIterator<AActor>It(GetWorld());It;++It){AActor*A=*It;if(!Have.Contains(A)&&(A->IsA<ACritter>()||A->IsA<AWeb>()||A->IsA<AAnts>()||A->IsA<ACan>()||A->IsA<AStandpipe>()||A->IsA<AFriendBee>())){FMover M;M.A=A;M.Last=A->GetActorLocation();Movers.Add(M);}}
}
void UUGVoice::OnBroke(AUGProp*Prop)
{
	TArray<UStaticMeshComponent*> Parts;Prop->GetComponents(Parts);
	for(auto*C:Parts)if(C!=Prop->Mesh&&C->IsSimulatingPhysics()&&!C->OnComponentHit.IsAlreadyBound(this,&UUGVoice::OnHit)){C->SetNotifyRigidBodyCollision(true);C->OnComponentHit.AddDynamic(this,&UUGVoice::OnHit);}
}
void UUGVoice::OnHit(UPrimitiveComponent*Me,AActor*Other,UPrimitiveComponent*O,FVector Impulse,const FHitResult&H)
{
	if(!Me||T<1.5f||!Me->IsSimulatingPhysics())return;const float M=FMath::Max(.3f,Me->GetMass());const float Dv=Impulse.Size()/M;if(Dv<38)return;
	const AUGProp*Pr=Cast<AUGProp>(Me->GetOwner());const bool Shard=Pr&&Pr->bBroken;
	if(Shard){if(Dv<70)return;if(T-ShardT>.05f){ShardT=T;ShardN=0;}if(++ShardN>4)return;}
	// one blow, once: hysteresis per pair, a new one must wait or be clearly harder
	const uint32 Ia=Me->GetUniqueID(),Ib=O?O->GetUniqueID():0;const uint64 K=(uint64)FMath::Min(Ia,Ib)<<32|FMath::Max(Ia,Ib);
	const float S=Dv;FPair&Pv=Pairs.FindOrAdd(K);const float Since=T-Pv.T;const float Gap=S>300?.05f:S>120?.09f:.16f;
	if(Pv.T>0&&(Since<Gap||(Since<.4f&&S<Pv.S*(1.25f-Since*1.6f))))return;Pv.T=T;Pv.S=S;
	const float Mass=Shard?FMath::Min(M,8.f):M;const FVector P=H.ImpactPoint;
	const bool Domino=Other&&Me->GetOwner()&&Other!=Me->GetOwner()&&Pr&&Cast<UStaticMeshComponent>(Me)&&Cast<UStaticMeshComponent>(Me)->GetStaticMesh()&&Cast<UStaticMeshComponent>(Me)->GetStaticMesh()->GetName().Contains(TEXT("PlantLabel"))&&Cast<UStaticMeshComponent>(O)&&Cast<UStaticMeshComponent>(O)->GetStaticMesh()&&Cast<UStaticMeshComponent>(O)->GetStaticMesh()->GetName().Contains(TEXT("PlantLabel"));
	auto Add=[&](int Mat,float SizeUU,float Str,uint32 Key,const AActor*Who,const char*Fam){FPend E;E.Mat=Mat;E.Fam=Fam?Vox::FamilyId(Fam):-1;if(E.Fam<0){ANSICHAR Nm[32];FCStringAnsi::Snprintf(Nm,32,"thud_%s",Vox::MatName(Mat));E.Fam=Vox::FamilyId(Nm);}if(E.Fam<0)return;E.P=P;E.S=FMath::Clamp(Str,.03f,1.6f);E.Size=SizeUU;E.Key=Key;E.Detail=true;E.Who=Who;Pend.Add(E);};
	const float Str=Dv/450.f*FMath::Clamp(FMath::Pow(Mass/20.f,.2f),.55f,1.5f);
	Add(MatOf(Me),SizeOf(Me),Str,Ia,Me->GetOwner(),Domino?"domino":nullptr);
	if(O&&!Domino&&(O->IsSimulatingPhysics()||Str>.14f)){const int Om=MatOf(O);if(Om!=MatOf(Me))Add(Om,SizeOf(O),Str*.55f,Ib,Other,nullptr);}
}

// ---------------------------------------------------------------- the jelly
void UUGVoice::OnJelly(const FJellyEvent&E)
{
	AJelly*Jl=J.Get();if(!Jl)return;const float Sz=Jl->Size,R=50*Sz;const bool Frost=Jl->Essence==EEssence::Frost;
	const TCHAR*N=nullptr;float S=1;
	switch(E.Kind){case FJellyEvent::Splat:N=TEXT("splat");S=FMath::Clamp(E.Power/900.f,.07f,1.5f);break;case FJellyEvent::Jump:N=TEXT("jump");S=E.Power/900.f;break;case FJellyEvent::Launch:N=TEXT("launch");S=E.Power/1400.f;break;
		case FJellyEvent::Peel:N=TEXT("peel");S=FMath::Clamp(E.Power/600.f,.2f,1.f);break;case FJellyEvent::Grab:N=TEXT("grab");S=.6f;break;case FJellyEvent::Puddle:N=TEXT("puddle_in");break;case FJellyEvent::Reform:N=TEXT("puddle_out");break;case FJellyEvent::Hurt:N=TEXT("hurt");break;}
	if(!N)return;
	FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(VoiceSurf),false,Jl);const FVector Nrm=E.N.IsNearlyZero()?FVector::UpVector:E.N;
	const bool On=GetWorld()->LineTraceSingleByChannel(H,E.P+Nrm*R,E.P-Nrm*(R+40),ECC_GameTraceChannel1,Q);
	const int Mat=On?MatOf(H.GetComponent()):Vox::Wood;
	if(Frost&&E.Kind==FJellyEvent::Jump){N=TEXT("thud_ice");S*=.6f;}
	FPend P;P.Fam=Vox::FamilyId(TCHAR_TO_ANSI(N));P.Mat=Mat;P.P=E.P;P.S=S;P.Size=R;P.Key=1;P.Hard=Frost?2.f:0.f;P.Who=Jl;Pend.Add(P);
	// what was landed on rings with its own voice, muffled by the gel
	if(E.Kind==FJellyEvent::Splat&&On&&S>.15f){const UPrimitiveComponent*C=H.GetComponent();if(C&&C->GetOwner()&&(C->GetOwner()->IsA<AUGProp>()||Mat==Vox::Glass||Mat==Vox::Tin))Contact(C->GetOwner(),FName(Vox::MatName(Mat)),E.P,E.Power*.55f,25*Sz*Sz*Sz,SizeOf(C),!Frost);}
}
void UUGVoice::Body(float Dt)
{
	AJelly*Jl=J.Get();if(!Jl||Jl->Body.NV==0)return;const auto&B=Jl->Body;const float Sz=Jl->Size,R=50*Sz;const FVector C=Jl->Com(),V=Jl->Vel(),Up=Jl->Up();
	FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(VoiceSurf),false,Jl);int Mat=Vox::Wood;uint32 Surf=0;float SurfSize=400;const UPrimitiveComponent*Under=nullptr;
	if(B.Touching>0&&GetWorld()->LineTraceSingleByChannel(H,C,C-(B.Touching>0?Up:FVector::UpVector)*(R*1.8f+30),ECC_GameTraceChannel1,Q)){Under=H.GetComponent();Mat=MatOf(Under);Surf=Under?Under->GetUniqueID():0;SurfSize=SizeOf(Under);}
	const float Prev=(float)FMath::Max(30,PrevTouch);const float Lost=FMath::Max(0,PrevTouch-B.Touching)/Prev+FMath::Max(0,PrevAnch-B.Anchored)/40.f,Got=FMath::Max(0,B.Touching-PrevTouch)/FMath::Max(30.f,(float)B.Touching);
	const float Accel=(V-PrevVel).Size()/FMath::Max(.001f,Dt);PrevVel=V;PrevTouch=B.Touching;PrevAnch=B.Anchored;
	Vox::Cmd G;G.Type=Vox::CmdGel;G.Mat=Mat;G.Key=Surf?Surf:1;
	const float P[15]={(float)C.X,(float)C.Y,(float)C.Z,Sz,(float)V.Size(),B.Touching>0?1.f:0.f,FMath::Min(1.f,Lost),FMath::Min(1.f,Got),WetAt(C-Up*R),B.MaxStretch,(float)Gel::Len(B.Omega),FMath::Min(Accel,20000.f),Jl->Melt,Jl->Essence==EEssence::Frost?1.f:0.f,SurfSize};for(int i=0;i<15;i++)G.P[i]=P[i];Send(G);
	// aiming winds the gel up; every notch of power creaks a little more
	if(Jl->In.Aim){if(!bAim||FMath::Abs(Jl->AimPower-AimSeen)>.1f){AimSeen=Jl->AimPower;Family(Jl,TEXT("stretch"),C,.45f+.55f*AimSeen,.85f+.45f*AimSeen);}}bAim=Jl->In.Aim;
	// wrung out: the water that leaves it lands
	WringT-=Dt;if(Jl->Wring>.7f&&Jl->SizeGoal>.62f&&WringT<=0){WringT=FMath::FRandRange(.09f,.22f);Family(Jl,TEXT("drip"),C-Up*R,FMath::FRandRange(.5f,1.f),1);}
	// growing past a size
	{const float Sg=Jl->SizeGoal;const int32 Now_=(Sg>=1.35f)+(Sg>=1.9f)+(Sg>=2.7f)+(Sg>=3.6f);if(SizeStage>=0&&Now_>SizeStage&&T>3)Family(Jl,FString::Printf(TEXT("grow_stage_%d"),Now_),C,1,1);SizeStage=Now_;}
	// loose leaves and petals stirred up, harder the faster it goes through them
	LitT-=Dt;if(LitT<=0){LitT=FMath::FRandRange(.16f,.34f);const float Sp=V.Size2D();if(B.Touching>0&&Sp>130)if(auto*L=ALitter::Get(GetWorld()))if(L->Awake>3)Family(Jl,Sp>520?TEXT("leaf_crackle"):TEXT("leaf_brush"),C-Up*R,FMath::Clamp(Sp/1100.f,.12f,.7f),FMath::FRandRange(.8f,1.2f));}
	// squeezing
	if(Jl->In.Clench&&!bClench)Family(Jl,TEXT("clench"),C,.8f,1);bClench=Jl->In.Clench;
	// the seams of the bench click as they pass under
	if(B.Touching>0&&FMath::Abs(C.Z)<R+25&&FMath::Abs(C.X)<3300&&FMath::Abs(C.Y)<1500&&V.Size2D()>80)
		for(float Y:{-840.f,-170.f,170.f,840.f})if((PrevY-Y)*(C.Y-Y)<0){Contact(this,"wood",FVector(C.X,Y,0),FMath::Abs(V.Y)*.25f+60,4,70,Jl->Essence!=EEssence::Frost);}
	PrevY=C.Y;
	// bumping into things: a new body under the skin is a knock on it
	TSet<FString> Now;int32 Last=-1;for(const auto&Ct:B.Contacts)if(Ct.Valid&&Ct.Body>=0&&Ct.Body!=Last){Last=Ct.Body;Now.Add(Jl->BodyName(Ct.Body));}
	for(const FString&Nm:Now){if(Touched.Contains(Nm))continue;if(const int32*Ix=ByName.Find(Nm)){const FProp&Pr=Props[*Ix];if(AUGProp*A=Pr.A.Get()){const float Sp=V.Size();if(Sp>90)Contact(A,FName(Vox::MatName(Pr.Mat)),A->Mesh->Bounds.Origin+(C-A->Mesh->Bounds.Origin).GetSafeNormal()*Pr.Size*.5f,Sp*.5f,FMath::Min(A->Mass,25*Sz*Sz*Sz),Pr.Size,Jl->Essence!=EEssence::Frost);}}}
	Touched=MoveTemp(Now);
}

// ---------------------------------------------------------------- everything else that moves
void UUGVoice::World_(float Dt)
{
	// the four nearest things that are really rolling or sliding
	struct FR{float D;int32 I;float Sp,W;};TArray<FR,TInlineAllocator<16>> Roll;
	for(int i=0;i<Props.Num();i++){AUGProp*A=Props[i].A.Get();if(!A||A->bFixed||A->bBroken||!A->Mesh->IsSimulatingPhysics()||!A->Mesh->RigidBodyIsAwake())continue;const FVector Vl=A->Mesh->GetPhysicsLinearVelocity();const float Sp=Vl.Size2D();if(Sp<45||FMath::Abs(Vl.Z)>90)continue;const float D=FVector::DistSquared(A->Mesh->Bounds.Origin,Ear);if(D<FMath::Square(2800.f))Roll.Add({D,i,Sp,(float)A->Mesh->GetPhysicsAngularVelocityInDegrees().Size()});}
	Roll.Sort([](const FR&A,const FR&B){return A.D<B.D;});
	for(int k=0;k<FMath::Min(4,Roll.Num());k++){const FProp&p=Props[Roll[k].I];AUGProp*A=p.A.Get();const float Turning=FMath::Clamp(Roll[k].W/120.f,0.f,1.f);
		const TCHAR*F=p.Marble?TEXT("marble_roll_loop"):(p.Mat==Vox::Clay||p.Mat==Vox::Ceramic||p.Mat==Vox::Glass||p.Mat==Vox::Tin||p.Mat==Vox::Brass)?TEXT("pot_roll_loop"):TEXT("wood_roll_loop");
		Loop(F,A->GetUniqueID(),A->Mesh->Bounds.Origin,FMath::Clamp(Roll[k].Sp/600.f,.08f,1.f)*(.45f+.55f*Turning)*FMath::Clamp(FMath::Pow(A->Mass/20.f,.2f),.6f,1.5f),FMath::Clamp(Roll[k].Sp/350.f,.2f,3.f),p.Size,FName(Vox::MatName(p.Mat)));}
	for(auto&M:Movers)
	{
		AActor*A=M.A.Get();if(!A)continue;const FVector P=A->GetActorLocation();const float Sp=(P-M.Last).Size()/FMath::Max(.001f,Dt);M.Last=P;const uint32 K=A->GetUniqueID();
		if(auto*Ants=Cast<AAnts>(A)){if(Ants->Path.Num()){FVector Best=Ants->Path[0];for(int i=0;i+1<Ants->Path.Num();i++){const FVector Q=FMath::ClosestPointOnSegment(Ear,Ants->Path[i],Ants->Path[i+1]);if(FVector::DistSquared(Q,Ear)<FVector::DistSquared(Best,Ear))Best=Q;}if(FVector::DistSquared(Best,Ear)<FMath::Square(1600.f))Loop(TEXT("ant_steps_loop"),K,Best,.8f,1,20,NAME_None);}continue;}
		if(FVector::DistSquared(P,Ear)>FMath::Square(4200.f)||(A->IsA<ACritter>()&&!A->IsA<ABeetle>()&&FVector::DistSquared(P,Ear)>FMath::Square(2000.f)))continue;
		if(auto*W=Cast<AWeb>(A)){const bool Caught=W->Catch>0,Torn=W->bTorn;if(Caught&&!(M.Flag&1))Family(W,TEXT("web_pluck"),W->Shake,.8f,1);if(Torn&&!(M.Flag&2))Family(W,TEXT("web_tear"),W->Shake,1,1);M.Flag=(Caught?1:0)|(Torn?2:0);continue;}
		if(auto*Can=Cast<ACan>(A)){if(Can->bSpilling&&Can->Water>0)Loop(TEXT("water_run_loop"),K,P+FVector(0,0,200),FMath::Min(1.f,Can->Water/8),1.2f,100,NAME_None);continue;}
		if(auto*Pi=Cast<AStandpipe>(A)){if(Pi->Hits>0){M.Acc=Pi->Hits!=M.Flag?0:M.Acc+Dt;M.Flag=Pi->Hits;const float L=Pi->Hits>=3?1.f:FMath::Max(0.f,1-M.Acc/3.f)*.4f*Pi->Hits;if(L>0)Loop(TEXT("water_run_loop"),K,P+FVector(0,0,260),L,1.6f,100,NAME_None);}continue;}
		if(auto*Be=Cast<AFriendBee>(A)){const float L=Be->HumLevel();if(L>.04f)Loop(TEXT("bee_buzz_loop"),K,Be->Where(),FMath::Min(1.f,L)*.26f,.8f+.25f*FMath::Min(1.f,L),60,NAME_None);continue;}
		if(Sp<12||Sp>4000)continue;
		if(A->IsA<ASnail>())Loop(TEXT("snail_slide"),K,P,FMath::Clamp(Sp/60.f,.3f,1.f),1,80,NAME_None);
		else if(A->IsA<AMoth>())Loop(TEXT("butterfly_flutter"),K,P,FMath::Clamp(Sp/250.f,.25f,.8f),1.5f,40,NAME_None);
		else if(A->IsA<ABeetle>()){M.Acc+=Sp*Dt;if(M.Acc>95){M.Acc=0;Contact(A,"chitin",P,90+Sp*.4f,30,130,false);Contact(A,"stone",P,40+Sp*.2f,30,300,false);}}
		else if(A->IsA<ASpider>()&&FVector::DistSquared(P,Ear)<FMath::Square(2200.f)){M.Acc+=Sp*Dt;if(M.Acc>55){M.Acc=0;Family(A,TEXT("spider_step"),P,.7f,1);}}
		else if(A->IsA<AWoodlouse>())Loop(TEXT("ant_steps_loop"),K,P,FMath::Clamp(Sp/200.f,.3f,1.f),.55f,30,NAME_None);
		else if(A->IsA<ALadybird>()&&Sp>150)Loop(TEXT("butterfly_flutter"),K,P,.5f,2.6f,30,NAME_None);
	}
	// the world beyond: one-shots, sparse and never on a beat, each from its own place
	auto Away=[&](float Lo,float Hi,float Up0,float Up1){const float a=FMath::FRandRange(0.f,6.2832f),d=FMath::FRandRange(Lo,Hi);return Ear+FVector(FMath::Cos(a)*d,FMath::Sin(a)*d,FMath::FRandRange(Up0,Up1));};
	const bool Above=Ear.Z>-600&&Bench<.5f&&Tube<.5f;
	BirdT-=Dt;if(BirdT<=0){BirdT=FMath::FRandRange(7.f,26.f);if(Above)Family(this,TEXT("bird_call"),Away(1200,2400,500,1300),FMath::FRandRange(.5f,1.1f),FMath::FRandRange(.9f,1.1f));}
	GustT-=Dt;if(GustT<=0){GustT=FMath::FRandRange(16.f,44.f);if(Above)Family(this,TEXT("glass_gust"),Away(900,1700,500,1200),FMath::FRandRange(.5f,1.1f),1);}
	IronT-=Dt;if(IronT<=0){IronT=FMath::FRandRange(13.f,41.f);Family(this,TEXT("iron_creak"),Away(800,1900,300,1100),FMath::FRandRange(.4f,1.f),FMath::FRandRange(.75f,1.2f));}
	FarT-=Dt;if(FarT<=0){FarT=FMath::FRandRange(4.f,15.f);Family(this,TEXT("drip"),Away(900,2200,-200,500),FMath::FRandRange(.5f,1.f),FMath::FRandRange(.7f,1.25f));}
	// water finding its way down: under the bench and by the pipe
	static const FVector At[5]={{-1800,-600,-1800},{900,520,-1800},{2200,-300,-2750},{-600,900,-2750},{-4350,1750,-2740}};
	for(int i=0;i<5;i++){Drip[i]-=Dt;if(Drip[i]<=0){Drip[i]=FMath::FRandRange(1.8f,6.5f);if(FVector::DistSquared(At[i],Ear)<FMath::Square(3200.f))Family(this,TEXT("drip"),At[i],FMath::FRandRange(.4f,1.f),1);}}
	if(auto*S=AStory::Get(GetWorld()))if(S->Done[AStory::Pipe])Loop(TEXT("water_run_loop"),77,FVector(-6200,0,-820),1,.9f,300,NAME_None);
}
void UUGVoice::Space(float Dt)
{
	SpaceT-=Dt;if(SpaceT>0)return;SpaceT=.25f;FCollisionQueryParams Q(SCENE_QUERY_STAT(VoiceSpace),false,J.Get());FHitResult H;
	const bool Roof=GetWorld()->LineTraceSingleByChannel(H,Ear,Ear+FVector(0,0,1400),ECC_Visibility,Q);const float Up=Roof?H.Distance:1e9f;
	int Near=0;for(int i=0;i<6;i++){const float a=i*1.0472f;if(GetWorld()->LineTraceSingleByChannel(H,Ear,Ear+FVector(FMath::Cos(a),FMath::Sin(a),0)*330,ECC_Visibility,Q))Near++;}
	Tube=(Near>=5&&Up<600)?1.f:Near>=5?.5f:0.f;Bench=(Ear.Z<-80&&FMath::Abs(Ear.X)<3400&&FMath::Abs(Ear.Y)<1600&&Up<1900)?1.f-Tube:0.f;
}
void UUGVoice::Duck()
{
	// the looping beds belong to the HUD, which sets them every frame; step them back after it does
	const float D=VoxEngine().Duck();auto*Pc=GetWorld()->GetFirstPlayerController();auto*Hud=Pc?Pc->GetHUD():nullptr;if(!Hud||!Synth)return;
	static const TCHAR*N[4]={TEXT("Amb"),TEXT("Under"),TEXT("Music"),TEXT("Bloom")};
	for(int i=0;i<4;i++)if(auto*Pp=FindFProperty<FObjectProperty>(AUGHud::StaticClass(),N[i]))if(auto*A=Cast<UAudioComponent>(Pp->GetObjectPropertyValue_InContainer(Hud))){if(A->VolumeMultiplier!=LastSet[i])Base[i]=A->VolumeMultiplier;LastSet[i]=Base[i]*(1-(i<2?.55f:.3f)*D);A->SetVolumeMultiplier(LastSet[i]);}
}
void UUGVoice::Tick(float Dt)
{
	Super::Tick(Dt);const double C0=FPlatformTime::Seconds();if(!bBound)Start();T+=Dt;
	if(!J.IsValid()){J=Cast<AJelly>(UGameplayStatics::GetPlayerPawn(this,0));if(J.IsValid())J->OnEvent.AddUObject(this,&UUGVoice::OnJelly);else return;}
	ScanT-=Dt;if(ScanT<=0){ScanT=2.f;Scan();}
	// the ear: the camera's orientation, but placed most of the way to the jelly, so distance is judged at its scale
	if(auto*Pc=GetWorld()->GetFirstPlayerController())if(Pc->PlayerCameraManager){const FVector Cm=Pc->PlayerCameraManager->GetCameraLocation();Right=FRotationMatrix(Pc->PlayerCameraManager->GetCameraRotation()).GetScaledAxis(EAxis::Y);/* ears go where the eyes go when a scene takes the camera */ static float Mix=.6f;const bool Away=J->bFree||Pc->GetViewTarget()!=J;Mix=FMath::FInterpTo(Mix,Away?0.f:.6f,GetWorld()->GetDeltaSeconds(),4.f);Ear=FMath::Lerp(Cm+(Away&&!J->bFree?Pc->PlayerCameraManager->GetCameraRotation().Vector()*850:FVector::ZeroVector),J->Com(),Mix);}
	Space(Dt);
	{Vox::Cmd C;C.Type=Vox::CmdListener;const float V[8]={(float)Ear.X,(float)Ear.Y,(float)Ear.Z,(float)Right.X,(float)Right.Y,(float)Right.Z,Bench,Tube};for(int i=0;i<8;i++)C.P[i]=V[i];Send(C);}
	if(auto*S=AStory::Get(GetWorld())){Vox::Cmd C;C.Type=Vox::CmdDuck;C.P[0]=S->Bars>.05f?.7f:0.f;Send(C);}
	Body(Dt);World_(Dt);Flush();Duck();
	if(Pairs.Num()>4000)Pairs.Reset();
	const double Spent=FPlatformTime::Seconds()-C0;CostSum+=Spent;CostN++;Worst=FMath::Max(Worst,Spent);
	if(bProbe){static float Buf[9600];const int N=FMath::Clamp((int)(Dt*Vox::Rate),64,4800);const double A=FPlatformTime::Seconds();if(!Synth){auto*S=NewObject<UUGVoiceSynth>(this);int32 Sr=0;S->Init(Sr);S->OnGenerateAudio(Buf,N*2);}ProbeMs+=(FPlatformTime::Seconds()-A)*1000;ProbeSec+=(double)N/Vox::Rate;for(int i=0;i<N*2;i++)ProbePeak=FMath::Max(ProbePeak,FMath::Abs(Buf[i]));}
}
// ---------------------------------------------------------------- bot words
static UUGVoice* Vc(UWorld*W){return W->GetSubsystem<UUGVoice>();}
static FBotWord WStart(TEXT("soundstart"),[](UWorld*W,const TArray<FString>&){if(auto*V=Vc(W))V->Mark(true);});
static FBotWord WStop(TEXT("soundstop"),[](UWorld*W,const TArray<FString>&){if(auto*V=Vc(W))V->Mark(false);});
static FBotWord WProbe(TEXT("soundprobe"),[](UWorld*W,const TArray<FString>&A){if(auto*V=Vc(W))V->SetProbe(!A.Num()||FCString::Atoi(*A[0])!=0);});
static FBotRead RHits(TEXT("sounds"),[](const UWorld*W){auto*V=W->GetSubsystem<UUGVoice>();return V?(double)V->Hits:0.0;});
static FBotWord WReport(TEXT("soundreport"),[](UWorld*W,const TArray<FString>&){if(auto*V=Vc(W))V->Report();});
