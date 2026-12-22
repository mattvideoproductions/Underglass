# meshes that are only pieces of one thing are tried through it and share its row
import re
PARENT=[(r'SM_WL_(?!Plate_2$)','SM_WL_Plate_2'),(r'SM_SB_(?!Abdomen$)','SM_SB_Abdomen'),(r'SM_AN_(?!Body$)','SM_AN_Body'),(r'SM_SP_(?!Body$)','SM_SP_Body'),(r'SM_LB_(?!Body$)','SM_LB_Body'),(r'SM_MO_(?!Body$)','SM_MO_Body'),(r'SM_EW_(?!Segment$)','SM_EW_Segment'),(r'SM_SN_(?!Shell$)','SM_SN_Shell'),
  (r'SM_DandelionSeed','SM_DandelionStalk'),(r'SM_(BalsamSeed|SeedPod_[LR])','SM_SeedPodStalk'),(r'SM_SundewPaddle','SM_Sundew'),(r'SM_Watch(Hour|Minute)Hand','SM_PocketWatch')]
def parent(n):
    for rx,p in PARENT:
        if re.match(rx,n):return p
    return None
