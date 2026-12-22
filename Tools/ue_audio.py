import unreal,glob,os
AT=unreal.AssetToolsHelpers.get_asset_tools();EAL=unreal.EditorAssetLibrary;T=[]
for f in glob.glob((__import__('os').environ.get('UG_ROOT','.')+'/Art/Export/audio/*.wav')):
    n=os.path.basename(f)[:-4]
    t=unreal.AssetImportTask();t.filename=f.replace('\\','/');t.destination_path='/Game/Audio';t.destination_name=n;t.automated=True;t.replace_existing=True;t.save=True;T.append(t)
AT.import_asset_tasks(T);unreal.log('AUDIO DONE %d'%sum(EAL.does_asset_exist('/Game/Audio/'+t.destination_name) for t in T))
