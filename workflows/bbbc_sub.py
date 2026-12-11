from pathlib import Path

from sophios.api.python import Step, Tool, Workflow

REPO = Path(__file__).resolve().parent.parent
ADAPTERS = REPO / 'cwl_adapters'
SOPHIOS_ADAPTERS = REPO.parent / 'sophios' / 'cwl_adapters'
IMAGES = 'bbbcdownload.outDir/BBBC/BBBC001/raw/Images/human_ht29_colon_cancer_1_images/'


def _download() -> Step:
    return Step('bbbcdownload', Tool.load(ADAPTERS / 'bbbcdownload.cwl')).bind(
        name='BBBC001',
        outDir=Path('bbbcdownload.outDir'),
    )


def _rename(images: object) -> Step:
    # NOTE: FilePattern {} syntax shadows python f-string {} syntax
    return Step('filerenaming', Tool.load(ADAPTERS / 'file-renaming.cwl')).bind(
        filePattern='.*_{row:c}{col:dd}f{f:dd}d{channel:d}.tif',
        inpDir=images,
        outDir=Path('file-renaming.outDir'),
        outFilePattern='x{row:dd}_y{col:dd}_p{f:dd}_c{channel:d}.tif',
    )


def workflow() -> Workflow:
    bbbcdownload = _download()
    subdirectory = Step('subdirectory', Tool.load(SOPHIOS_ADAPTERS / 'subdirectory.cwl')).bind(
        directory=bbbcdownload.outputs.outDir,
        glob_pattern=IMAGES,
    )
    filerenaming = _rename(subdirectory.outputs.subdirectory)
    return Workflow('bbbc_sub_py', steps=[bbbcdownload, subdirectory, filerenaming])


def workflow2() -> Workflow:
    """The same pipeline with the subdirectory step wrapped in a sub-workflow."""
    bbbcdownload = _download()
    # The sub-workflow leaves `directory` unbound, so it becomes the sub-workflow's own input.
    inner = Step('subdirectory', Tool.load(SOPHIOS_ADAPTERS / 'subdirectory.cwl')).bind(glob_pattern=IMAGES)
    subworkflow = Step('subworkflow', Workflow('bbbc_sub_sub_py', steps=[inner])).bind(
        directory=bbbcdownload.outputs.outDir,
    )
    filerenaming = _rename(subworkflow.outputs.subdirectory)
    return Workflow('bbbc_sub_py', steps=[bbbcdownload, subworkflow, filerenaming])


if __name__ == '__main__':
    workflow2().run()
