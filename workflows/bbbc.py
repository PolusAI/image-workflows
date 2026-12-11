from pathlib import Path

from sophios.api.python import Step, Tool, Workflow
from sophios.api.python.types import Outputs

REPO = Path(__file__).resolve().parent.parent
ADAPTERS = REPO / 'cwl_adapters'
SOPHIOS_ADAPTERS = REPO.parent / 'sophios' / 'cwl_adapters'


def workflow() -> Workflow:
    bbbcdownload = Step('bbbcdownload', Tool.load(ADAPTERS / 'bbbcdownload.cwl')).bind(
        name='BBBC001',
        outDir=Path('bbbcdownload.outDir'),
    )

    subdirectory = Step('subdirectory', Tool.load(SOPHIOS_ADAPTERS / 'subdirectory.cwl')).bind(
        directory=bbbcdownload.outputs.outDir,
        glob_pattern='bbbcdownload.outDir/BBBC/BBBC001/raw/Images/human_ht29_colon_cancer_1_images/',
    )

    # NOTE: FilePattern {} syntax shadows python f-string {} syntax
    filerenaming = Step('filerenaming', Tool.load(ADAPTERS / 'file-renaming.cwl')).bind(
        filePattern='.*_{row:c}{col:dd}f{f:dd}d{channel:d}.tif',
        inpDir=subdirectory.outputs.subdirectory,
        outDir=Path('file-renaming.outDir'),
        outFilePattern='x{row:dd}_y{col:dd}_p{f:dd}_c{channel:d}.tif',
    )

    omeconverter = Step('omeconverter', Tool.load(ADAPTERS / 'ome-converter.cwl')).bind(
        inpDir=filerenaming.outputs.outDir,
        filePattern='.*.tif',
        outDir=Path('omeconverter.outDir'),
    )

    montage = Step('montage', Tool.load(ADAPTERS / 'montage.cwl')).bind(
        inpDir=omeconverter.outputs.outDir,
        filePattern='x00_y03_p{p:dd}_c0.ome.tif',
        layout='p',
        outDir=Path('montage.outDir'),
    )

    image_assembler = Step('image_assembler', Tool.load(ADAPTERS / 'image_assembler.cwl')).bind(
        stitchPath=montage.outputs.outDir,
        imgPath=omeconverter.outputs.outDir,
        outDir=Path('image_assembler.outDir'),
    )

    precompute_slide = Step('precompute_slide', Tool.load(ADAPTERS / 'precompute_slide.cwl')).bind(
        inpDir=image_assembler.outputs.outDir,
        pyramidType='Zarr',
        imageType='Intensity',
        outDir=Path('precompute_slide.outDir'),
    )

    steps = [bbbcdownload,
             subdirectory,
             filerenaming,
             omeconverter,
             montage,
             image_assembler,
             precompute_slide]
    # Two steps make a `preview_json` nobody reads, so the outputs are named here.
    return Workflow('bbbc_py', steps=steps, outputs=Outputs(outDir=precompute_slide.outputs.outDir))


if __name__ == '__main__':
    workflow().run()
