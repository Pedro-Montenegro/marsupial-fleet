"""Script do Fusion 360: exporta só os corpos VISÍVEIS, um STL por corpo,
e gera um manifesto.csv com componente, caixa envolvente (mm, coordenadas
da montagem), massa e a matriz 4x4 da ocorrência (t00..t33, translação em
mm). O Fusion grava o STL nas coordenadas LOCAIS do componente; a matriz
leva cada corpo para a posição da montagem (aplicada depois, no ROS).

Como usar: Utilities > Add-Ins > Scripts and Add-Ins (Shift+S) > Create >
Script (Python), nome "exportar_visiveis" > Edit > cole este arquivo > salve
> Run. Escolha uma pasta vazia.
"""
import csv
import os
import re
import traceback

import adsk.core
import adsk.fusion

# False = gera só o manifesto.csv (com as matrizes), sem regravar os STLs.
EXPORTAR_STL = False


def _safe(name):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", name).strip("_")[:80]


def _iter_bodies(root):
    for body in root.bRepBodies:
        yield "root", None, body
    for occ in root.allOccurrences:
        # bRepBodies de uma ocorrência são proxies, no contexto da montagem
        for body in occ.bRepBodies:
            yield occ.fullPathName, occ, body


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        design = adsk.fusion.Design.cast(app.activeProduct)
        if not design:
            ui.messageBox("Abra a montagem no workspace Design antes.")
            return

        dlg = ui.createFolderDialog()
        dlg.title = "Pasta (vazia) para os STLs"
        if dlg.showDialog() != adsk.core.DialogResults.DialogOK:
            return
        out_dir = dlg.folder

        em = design.exportManager
        rows, skipped, n = [], 0, 0
        for comp_path, occ, body in _iter_bodies(design.rootComponent):
            # isVisible já considera a visibilidade dos componentes-pai
            if not body.isVisible or not body.isSolid:
                skipped += 1
                continue
            n += 1
            fname = "%03d_%s__%s.stl" % (
                n, _safe(comp_path.split("+")[-1]), _safe(body.name))
            if EXPORTAR_STL:
                opts = em.createSTLExportOptions(
                    body, os.path.join(out_dir, fname))
                opts.isBinaryFormat = True
                opts.sendToPrintUtility = False
                opts.meshRefinement = (
                    adsk.fusion.MeshRefinementSettings.MeshRefinementLow)
                em.execute(opts)

            bb = body.boundingBox  # cm, coordenadas da montagem
            try:
                mass = body.physicalProperties.mass  # kg
            except Exception:
                mass = ""
            if occ is not None:
                m = list(occ.transform2.asArray())  # linha a linha, cm
            else:
                m = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
            for i in (3, 7, 11):
                m[i] *= 10.0  # translação cm -> mm
            rows.append([
                fname, comp_path, body.name,
                *(round(v * 10.0, 2) for v in (
                    bb.minPoint.x, bb.minPoint.y, bb.minPoint.z,
                    bb.maxPoint.x, bb.maxPoint.y, bb.maxPoint.z)),
                mass, *[round(x, 6) for x in m],
            ])

        with open(os.path.join(out_dir, "manifesto.csv"), "w",
                  newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["arquivo", "componente", "corpo",
                        "min_x_mm", "min_y_mm", "min_z_mm",
                        "max_x_mm", "max_y_mm", "max_z_mm", "massa_kg"]
                       + ["t%d%d" % (i, j) for i in range(4) for j in range(4)])
            w.writerows(rows)

        ui.messageBox("%s %d corpos visíveis (%d ignorados).\n%s"
                      % ("STL + manifesto:" if EXPORTAR_STL
                         else "Só manifesto:", n, skipped, out_dir))
    except Exception:
        if ui:
            ui.messageBox("Falhou:\n" + traceback.format_exc())
