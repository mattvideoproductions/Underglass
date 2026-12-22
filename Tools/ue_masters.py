import unreal
R=unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
EAL=unreal.EditorAssetLibrary;MEL=unreal.MaterialEditingLibrary;AT=unreal.AssetToolsHelpers.get_asset_tools();P=unreal.MaterialProperty
exec(open(R+'Tools/ue_matlib.py').read())
masters();unreal.log('MASTERS DONE')
