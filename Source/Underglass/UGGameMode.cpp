#include "UGGameMode.h"
#include "Jelly.h"
#include "UGHud.h"
#include "Engine/Engine.h"
AUGGameMode::AUGGameMode(){
#if !WITH_EDITOR
	GAreScreenMessagesEnabled=false; // no engine notices over a player's picture
#endif
	DefaultPawnClass=AJelly::StaticClass();HUDClass=AUGHud::StaticClass();}
