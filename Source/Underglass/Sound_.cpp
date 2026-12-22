#include "Sound_.h"
#include "Voice_.h"
#include "Engine/World.h"
static UUGVoice* Voice(const UObject*Ctx){UWorld*W=Ctx?Ctx->GetWorld():nullptr;return W?W->GetSubsystem<UUGVoice>():nullptr;}
void UGPreloadSounds(){UUGVoice::Prepare();} // the grain bank and the reverbs are ready before the first splash
void UGSound(const UObject*Ctx,const FString&Fam,const FVector&P,float Vol,float Pitch){if(auto*V=Voice(Ctx))V->Family(Ctx,Fam,P,Vol,Pitch);}
void UGContact(const UObject*Ctx,FName Stuff,const FVector&P,float Speed,float Mass,float SizeUU,bool bSoft){if(auto*V=Voice(Ctx))V->Contact(Ctx,Stuff,P,Speed,Mass,SizeUU,bSoft);}
void UGVoiceLoop(const UObject*Ctx,const FString&Fam,uint32 Key,const FVector&P,float Level,float Rate,float SizeUU,FName Stuff){if(auto*V=Voice(Ctx))V->Loop(Fam,Key,P,Level,Rate,SizeUU,Stuff);}
