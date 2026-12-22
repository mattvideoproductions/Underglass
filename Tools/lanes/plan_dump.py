import unreal,json
unreal.EditorLoadingAndSavingUtils.load_map('/Game/Maps/Garden');o=[]
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    c,e=a.get_actor_bounds(False);o.append([a.get_actor_label(),str(a.get_folder_path()),[round(v/100,1) for v in(c.x,c.y,c.z,e.x,e.y,e.z)]])
json.dump(o,open(__import__('os').environ['UG_ROOT']+'Saved/UG/plan.json','w'));unreal.log('PLAN %d'%len(o))
