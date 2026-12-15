from pathlib import Path

from sophios.api.python import Outputs, Step, Tool, Workflow

REPO = Path(__file__).resolve().parent.parent
TOOLS = REPO / 'tools'


def workflow() -> Workflow:
    bbbcdownload = Step('bbbcdownload', Tool.load(TOOLS / 'bbbcdownload.wic')).bind(
        name='BBBC001',
        outDir=Path('bbbcdownload.outDir'),
    )

    subdirectory = Step('subdirectory', Tool.load('std/subdirectory')).bind(
        directory=bbbcdownload.outputs.outDir,
        glob_pattern='BBBC/BBBC001/raw/Images/human_ht29_colon_cancer_1_images',
    )

    # NOTE: FilePattern {} syntax shadows python f-string {} syntax
    filerenaming = Step('filerenaming', Tool.load(TOOLS / 'file_renaming.wic')).bind(
        filePattern='.*_{row:c}{col:dd}f{f:dd}d{channel:d}.tif',
        inpDir=subdirectory.outputs.subdirectory,
        outDir=Path('file-renaming.outDir'),
        outFilePattern='x{row:dd}_y{col:dd}_p{f:dd}_c{channel:d}.tif',
    )

    omeconverter = Step('omeconverter', Tool.load(TOOLS / 'ome_converter.wic')).bind(
        inpDir=filerenaming.outputs.outDir,
        filePattern='.*.tif',
        outDir=Path('omeconverter.outDir'),
    )

    montage = Step('montage', Tool.load(TOOLS / 'montage.wic')).bind(
        inpDir=omeconverter.outputs.outDir,
        filePattern='x00_y03_p{p:dd}_c0.ome.tif',
        layout='p',
        outDir=Path('montage.outDir'),
    )

    image_assembler = Step('image_assembler', Tool.load(TOOLS / 'image_assembler.wic')).bind(
        stitchPath=montage.outputs.outDir,
        imgPath=omeconverter.outputs.outDir,
        outDir=Path('image_assembler.outDir'),
    )

    precompute_slide = Step('precompute_slide', Tool.load(TOOLS / 'precompute_slide.wic')).bind(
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
