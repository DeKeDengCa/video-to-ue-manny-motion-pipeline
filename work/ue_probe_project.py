import unreal


def main():
    project_dir = unreal.Paths.project_dir()
    project_content = unreal.Paths.project_content_dir()
    print(f"project_dir={project_dir}")
    print(f"content_dir={project_content}")
    print(f"engine_version={unreal.SystemLibrary.get_engine_version()}")


main()
