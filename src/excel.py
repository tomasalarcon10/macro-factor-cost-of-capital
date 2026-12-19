"""Build the two Excel workbooks (Spanish) from data/raw and outputs/:
excel/87_Teoria_Regresion_Multiple.xlsx   - CAPM vs regresión múltiple, valores p, R² ajustado, ANOVA y prueba F parcial, VIF, errores de White, Análisis de datos; trampas, traductor y funciones
excel/87_Esqueleto_Factores_Macro.xlsx    - datos mensuales, regresión con ESTIMACION.LINEAL para el sector que elijas, ANOVA, F parcial, VIF, errores de White paso a paso, escenario, costo de capital y ejercicios
Formulas are stored in Excel's internal (English) form; Excel in Spanish shows them as ESTIMACION.LINEAL, DISTR.T.2C, etc., with ';'.
"""
import datetime
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
XL = ROOT / "excel"
F = "Arial"
BLUE, BLACK, GREEN, WHITE = "0000FF", "000000", "008000", "FFFFFF"
YELLOW = PatternFill("solid", fgColor="FFFF00")
HEAD = PatternFill("solid", fgColor="1F2430")
SOFT = PatternFill("solid", fgColor="EEF4F6")
THIN = Border(bottom=Side(style="thin", color="D0D5DD"))
SRC = "Fuentes: precios mensuales de Yahoo Finance (acciones de mi universo que cotizan en dólares, SPY, Brent, T-bill y bono a 10 años) y tasas de política e inflación del BIS (stats.bis.org), oct 2016 - sep 2026."


def font(cell, color=BLACK, bold=False, size=10, italic=False):
    cell.font = Font(name=F, color=color, bold=bold, size=size, italic=italic)


def title(ws, text, sub=None):
    ws["A1"] = text
    font(ws["A1"], bold=True, size=14)
    if sub:
        ws["A2"] = sub
        font(ws["A2"], color="5B6475", italic=True)


def header(ws, row, labels, col=1):
    for j, t in enumerate(labels):
        c = ws.cell(row=row, column=col + j, value=t)
        c.fill = HEAD
        font(c, WHITE, bold=True)
        c.alignment = Alignment(wrap_text=True, vertical="center")


def put(ws, ref, v, color=BLACK, fmt=None, bold=False, fill=None, wrap=False):
    c = ws[ref]
    c.value = v
    font(c, color, bold)
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill
    if wrap:
        c.alignment = Alignment(wrap_text=True, vertical="top")
    return c


def widths(ws, w):
    for i, x in enumerate(w, 1):
        ws.column_dimensions[get_column_letter(i)].width = x


def rows(ws, start, data, wrap=True, fmts=None):
    for i, r in enumerate(data):
        for j, v in enumerate(r):
            c = ws.cell(row=start + i, column=1 + j, value=v)
            font(c)
            c.alignment = Alignment(wrap_text=wrap, vertical="top")
            c.border = THIN
            if fmts and fmts[j]:
                c.number_format = fmts[j]


import sys  # noqa: E402

from openpyxl.worksheet.datavalidation import DataValidation  # noqa: E402
from openpyxl.worksheet.formula import ArrayFormula  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from data import FACTORS, panel  # noqa: E402
from fetch import SECTORS  # noqa: E402

SEC = list(SECTORS)
ES = {"MKT": "Exceso de retorno del mercado (SPY)", "dFED": "Cambio tasa Fed (pp)", "dBANREP": "Cambio tasa BanRep (pp)",
      "dINF_US": "Cambio inflación EE. UU. (pp)", "dINF_CO": "Cambio inflación Colombia (pp)", "OIL": "Retorno del Brent"}
SEC_ES = {"Technology": "Tecnología", "Financials": "Financiero", "Energy": "Energía", "Healthcare": "Salud", "Communication": "Comunicaciones",
          "Consumer cyclical": "Consumo cíclico", "Materials": "Materiales"}
N = 120
R1, R2 = 5, 124
DEFAULT = "Energía"


def styled_header(ws, r):
    for c in ws[r]:
        if c.value is not None:
            c.fill = HEAD
            font(c, WHITE, bold=True)


def esqueleto(m, p):
    wb = Workbook()
    ws = wb.active
    ws.title = "Leeme"
    title(ws, "Proyecto 87 · Esqueleto: ¿qué variables macro explican el retorno de los sectores más allá del beta?", "Fórmulas nativas; cambia el sector en Regresion!B3 y todo se recalcula.")
    rows(ws, 4, [
        ["Convención", "Significado"],
        ["Texto azul", "Dato (precios, tasas, inflación) o supuesto"],
        ["Texto negro", "Fórmula"],
        ["Texto verde", "Viene de otra hoja"],
        ["Fondo amarillo", "Celda para experimentar (sector, prima de riesgo, choques)"],
        ["Hojas", "Datos → Matriz (Y, X, residuos) → Regresion (CAPM, múltiple, ANOVA, F parcial) → White (errores robustos y VIF paso a paso) → Escenario → Costo_capital → Ejercicios"],
        ["Herramienta", "Puedes repetir la regresión con Datos > Análisis de datos > Regresión: Rango Y = Matriz!B4:B124, Rango X = Matriz!D4:I124, marca Rótulos. Debe dar los mismos coeficientes, R², ANOVA y errores clásicos. La herramienta NO calcula errores de White ni VIF: por eso están en la hoja White."],
        ["Unidades", "Retornos mensuales en decimales (0,05 = 5%). Cambios de tasas e inflación en puntos porcentuales (0,25 = 25 pb)."],
        ["Fuente", SRC],
    ])
    styled_header(ws, 4)
    font(ws["B5"], BLUE)
    font(ws["B7"], GREEN)
    ws["B8"].fill = YELLOW
    widths(ws, [16, 120])

    ws = wb.create_sheet("Datos")
    title(ws, "Excesos de retorno mensuales por sector (USD) y factores macro", SRC)
    hdr = ["Mes"] + [SEC_ES[s] for s in SEC] + [ES[f] for f in FACTORS] + ["Tasa libre de riesgo mensual"]
    header(ws, 4, hdr)
    for i, (mo, row) in enumerate(p.iterrows()):
        r = R1 + i
        put(ws, f"A{r}", mo, BLUE)
        for j, s in enumerate(SEC + FACTORS + ["RF"]):
            col = get_column_letter(2 + j)
            fmt = "0.00" if s in FACTORS[1:5] else "0.00%"
            put(ws, f"{col}{r}", round(float(row[s]), 10), BLUE, fmt)
    ws.row_dimensions[4].height = 44
    widths(ws, [9] + [11] * 7 + [13] * 6 + [11])
    ws.freeze_panes = "B5"

    ws = wb.create_sheet("Matriz")
    title(ws, "Matriz de diseño: Y del sector elegido, constante, X y residuos", "Fila 3: coeficientes de la regresión múltiple (desde Regresion)")
    header(ws, 4, ["Mes", "Y (sector elegido)", "Constante"] + FACTORS + ["Ajustado", "Residuo e", "e²"])
    put(ws, "A3", "Coeficientes →", bold=True)
    for j in range(7):
        put(ws, f"{get_column_letter(3 + j)}3", f"=Regresion!B{17 + j}", GREEN, "0.0000")
    for i in range(N):
        r = R1 + i
        put(ws, f"A{r}", f"=Datos!A{r}", GREEN)
        put(ws, f"B{r}", f"=INDEX(Datos!$B{r}:$H{r},MATCH(Regresion!$B$3,Datos!$B$4:$H$4,0))", fmt="0.00%")
        put(ws, f"C{r}", 1)
        for j in range(6):
            src = get_column_letter(9 + j)
            put(ws, f"{get_column_letter(4 + j)}{r}", f"=Datos!{src}{r}", GREEN, "0.00" if 1 <= j <= 4 else "0.00%")
        put(ws, f"J{r}", f"=SUMPRODUCT($C$3:$I$3,C{r}:I{r})", fmt="0.00%")
        put(ws, f"K{r}", f"=B{r}-J{r}", fmt="0.00%")
        put(ws, f"L{r}", f"=K{r}^2", fmt="0.000000")
    widths(ws, [9, 12, 10] + [9] * 6 + [10, 10, 11])
    ws.freeze_panes = "B5"

    Y, X = "Matriz!$B$5:$B$124", "Matriz!$D$5:$I$124"
    L = f"LINEST({Y},{X},TRUE,TRUE)"
    LC = f"LINEST({Y},Matriz!$D$5:$D$124,TRUE,TRUE)"
    ws = wb.create_sheet("Regresion")
    title(ws, "CAPM vs regresión múltiple con ESTIMACION.LINEAL", "ESTIMACION.LINEAL devuelve los coeficientes al revés (último X primero): por eso se usa INDICE(…;1;7-j)")
    put(ws, "A3", "Sector (elige de la lista)", bold=True)
    put(ws, "B3", DEFAULT, BLUE, fill=YELLOW, bold=True)
    dv = DataValidation(type="list", formula1="=Datos!$B$4:$H$4", allow_blank=False)
    ws.add_data_validation(dv)
    dv.add("B3")
    put(ws, "A5", "CAPM: exceso del sector = α + β · exceso del mercado", bold=True, fill=SOFT)
    capm = [("α (intercepto mensual)", f"=INDEX({LC},1,2)", "0.0000"), ("β", f"=INDEX({LC},1,1)", "0.000"), ("Error estándar de β", f"=INDEX({LC},2,1)", "0.000"),
            ("R²", f"=INDEX({LC},3,1)", "0.000"), ("R² ajustado", "=1-(1-B9)*(B12-1)/(B12-2)", "0.000"), ("SC residual (SSE)", f"=INDEX({LC},5,2)", "0.000000"),
            ("n (meses)", f"=COUNT({Y})", "0"), ("Comprobación: β = PENDIENTE(Y; mercado)", f"=SLOPE({Y},Matriz!$D$5:$D$124)", "0.000")]
    for i, (lab, f, fm) in enumerate(capm):
        put(ws, f"A{6 + i}", lab)
        put(ws, f"B{6 + i}", f, fmt=fm)
    header(ws, 16, ["Regresor", "Coeficiente", "Error estándar clásico", "t clásico", "p clásico", "Error estándar White", "t White", "p White", "VIF", "¿Significativo al 5% (White)?"])
    names = ["Intercepto (α mensual)"] + [ES[f] for f in FACTORS]
    for j in range(7):
        r = 17 + j
        cidx = 7 if j == 0 else 7 - j
        put(ws, f"A{r}", names[j])
        put(ws, f"B{r}", f"=INDEX({L},1,{cidx})", fmt="0.0000")
        put(ws, f"C{r}", f"=INDEX({L},2,{cidx})", fmt="0.0000")
        put(ws, f"D{r}", f"=B{r}/C{r}", fmt="0.00")
        put(ws, f"E{r}", f"=_xlfn.T.DIST.2T(ABS(D{r}),$B$30)", fmt="0.0000")
        put(ws, f"F{r}", f"=SQRT(INDEX(White!$B$35:$H$41,{j + 1},{j + 1}))", GREEN, "0.0000")
        put(ws, f"G{r}", f"=B{r}/F{r}", fmt="0.00")
        put(ws, f"H{r}", f"=_xlfn.T.DIST.2T(ABS(G{r}),$B$30)", fmt="0.0000")
        if j:
            put(ws, f"I{r}", f"=INDEX(White!$K$15:$P$20,{j},{j})", GREEN, "0.00")
        put(ws, f"J{r}", f"=IF(H{r}<0.05,\"Sí\",\"No\")")
    summ = [("R²", f"=INDEX({L},3,1)", "0.000"), ("R² ajustado", "=1-(1-B26)*(B12-1)/B30", "0.000"), ("Error estándar de la regresión", f"=INDEX({L},3,2)", "0.0000"),
            ("F global", f"=INDEX({L},4,1)", "0.00"), ("Grados de libertad residuales (n − k − 1)", f"=INDEX({L},4,2)", "0"), ("p del F global", "=_xlfn.F.DIST.RT(B29,6,B30)", "0.0E+00")]
    put(ws, "A25", "Bondad de ajuste del modelo múltiple", bold=True, fill=SOFT)
    for i, (lab, f, fm) in enumerate(summ):
        put(ws, f"A{26 + i}", lab)
        put(ws, f"B{26 + i}", f, fmt=fm)
    put(ws, "A33", "Tabla ANOVA", bold=True, fill=SOFT)
    header(ws, 34, ["Fuente", "Grados de libertad", "Suma de cuadrados", "Cuadrado medio", "F", "Valor p"])
    rows(ws, 35, [
        ["Regresión", 6, f"=INDEX({L},5,1)", "=C35/B35", "=D35/D36", "=_xlfn.F.DIST.RT(E35,B35,B36)"],
        ["Residuos", "=B30", f"=INDEX({L},5,2)", "=C36/B36", None, None],
        ["Total", "=B35+B36", "=C35+C36", None, None, None],
    ], fmts=[None, "0", "0.000000", "0.0000000", "0.00", "0.0E+00"])
    put(ws, "A39", "Prueba F parcial: ¿los 5 factores macro aportan algo sobre el CAPM?", bold=True, fill=SOFT)
    pf = [("SSE del CAPM (modelo restringido)", "=B11", "0.000000"), ("SSE del modelo múltiple", "=C36", "0.000000"), ("Restricciones q", 5, "0"),
          ("F parcial = ((SSE_r − SSE_c)/q) / (SSE_c/(n − k − 1))", "=((B40-B41)/B42)/(B41/B30)", "0.00"), ("Valor p", "=_xlfn.F.DIST.RT(B43,B42,B30)", "0.0000"),
          ("Versión robusta (Wald con errores de White): F", "=White!B46", "0.00"), ("Valor p robusto", "=_xlfn.F.DIST.RT(B45,5,B30)", "0.0000")]
    for i, (lab, f, fm) in enumerate(pf):
        put(ws, f"A{40 + i}", lab)
        put(ws, f"B{40 + i}", f, GREEN if "White" in str(f) else BLACK, fm, fill=YELLOW if lab.startswith("Restricciones") else None)
    widths(ws, [52, 14, 16, 11, 11, 16, 10, 11, 8, 16])

    ws = wb.create_sheet("White")
    title(ws, "Errores de White (HC0) y VIF paso a paso", "V_White = (X'X)⁻¹ · X' diag(e²) X · (X'X)⁻¹. Las matrices usan MINVERSA y MMULT (fórmulas matriciales).")
    labels = ["Constante"] + FACTORS
    cols = [get_column_letter(3 + j) for j in range(7)]

    def block(r0, name, fill_fn, fmt):
        put(ws, f"A{r0 - 1}", name, bold=True, fill=SOFT)
        for j, lab in enumerate(labels):
            put(ws, f"{get_column_letter(2 + j)}{r0 - 1}", lab, bold=True)
            put(ws, f"A{r0 + j}", lab, bold=True)
        if fill_fn:
            for a in range(7):
                for b in range(7):
                    put(ws, f"{get_column_letter(2 + b)}{r0 + a}", fill_fn(a, b), fmt=fmt)
    block(5, "X'X (SUMAPRODUCTO de columnas de la Matriz)", lambda a, b: f"=SUMPRODUCT(Matriz!{cols[a]}$5:{cols[a]}$124,Matriz!{cols[b]}$5:{cols[b]}$124)", "0.0000")
    block(15, "X' diag(e²) X: el 'relleno' del sándwich", lambda a, b: f"=SUMPRODUCT(Matriz!{cols[a]}$5:{cols[a]}$124,Matriz!{cols[b]}$5:{cols[b]}$124,Matriz!$L$5:$L$124)", "0.000000")
    block(25, "(X'X)⁻¹ = MINVERSA(X'X)", None, None)
    ws["B25"] = ArrayFormula("B25:H31", "=MINVERSE(B5:H11)")
    block(35, "V_White = (X'X)⁻¹ · X' diag(e²) X · (X'X)⁻¹", None, None)
    ws["B35"] = ArrayFormula("B35:H41", "=MMULT(MMULT(B25:H31,B15:H21),B25:H31)")
    for r in list(range(25, 32)) + list(range(35, 42)):
        for c in range(2, 9):
            ws.cell(row=r, column=c).number_format = "0.000000"
            font(ws.cell(row=r, column=c))
    put(ws, "A44", "Prueba de Wald robusta para los 5 factores macro", bold=True, fill=SOFT)
    put(ws, "A45", "W = b' V⁻¹ b (b = coeficientes macro, V = submatriz de White)")
    ws["B45"] = ArrayFormula("B45", "=MMULT(MMULT(TRANSPOSE(Regresion!B19:B23),MINVERSE(D37:H41)),Regresion!B19:B23)")
    ws["B45"].number_format = "0.00"
    put(ws, "A46", "F robusto = W / 5")
    put(ws, "B46", "=B45/5", fmt="0.00")
    put(ws, "J3", "VIF: diagonal de la inversa de la matriz de correlaciones de los X", bold=True)
    for j, f in enumerate(FACTORS):
        put(ws, f"{get_column_letter(11 + j)}4", f, bold=True)
        put(ws, f"J{5 + j}", f, bold=True)
        put(ws, f"{get_column_letter(11 + j)}14", f, bold=True)
        put(ws, f"J{15 + j}", f, bold=True)
        for k in range(6):
            put(ws, f"{get_column_letter(11 + k)}{5 + j}", f"=CORREL(Matriz!{cols[1 + j]}$5:{cols[1 + j]}$124,Matriz!{cols[1 + k]}$5:{cols[1 + k]}$124)", fmt="0.00")
    put(ws, "J13", "Inversa de la matriz de correlaciones (su diagonal es el VIF)", bold=True)
    ws["K15"] = ArrayFormula("K15:P20", "=MINVERSE(K5:P10)")
    for r in range(15, 21):
        for c in range(11, 17):
            ws.cell(row=r, column=c).number_format = "0.00"
            font(ws.cell(row=r, column=c))
    put(ws, "J23", "Comprobación: error clásico² = s² · diagonal de (X'X)⁻¹", bold=True)
    for j in range(7):
        put(ws, f"J{24 + j}", labels[j])
        put(ws, f"K{24 + j}", f"=SQRT(Regresion!$B$28^2*INDEX($B$25:$H$31,{j + 1},{j + 1}))", fmt="0.0000")
        put(ws, f"L{24 + j}", f"=Regresion!C{17 + j}", GREEN, "0.0000")
    widths(ws, [44] + [11] * 7 + [3, 22] + [10] * 6)

    ws = wb.create_sheet("Escenario")
    title(ws, "Escenario macro de un mes", "Exceso de retorno esperado = Σ β · choque (sin el intercepto). Cambia los choques amarillos.")
    header(ws, 4, ["Factor", "Choque", "β del sector", "Contribución"])
    sc = m["scenario"]
    for j, f in enumerate(FACTORS):
        r = 5 + j
        put(ws, f"A{r}", ES[f])
        put(ws, f"B{r}", sc[f], BLUE, "0.00%" if f in ("MKT", "OIL") else "0.00", fill=YELLOW)
        put(ws, f"C{r}", f"=Regresion!B{18 + j}", GREEN, "0.0000")
        put(ws, f"D{r}", f"=B{r}*C{r}", fmt="0.00%")
    put(ws, "A12", "Exceso de retorno esperado del sector", bold=True)
    put(ws, "D12", "=SUM(D5:D10)", fmt="0.00%", bold=True, fill=SOFT)
    widths(ws, [40, 12, 14, 14])

    ws = wb.create_sheet("Costo_capital")
    title(ws, "Costo del patrimonio: CAPM con el beta del sector", "ke = rf + β · prima de mercado. Los factores macro no tienen prima significativa (Fama-MacBeth en el README), así que no suman al costo.")
    cc = [("Tasa libre de riesgo (bono 10 años EE. UU., sep 2026)", m["rf_now"], "0.00%", BLUE, YELLOW), ("Prima de riesgo de mercado", m["erp"], "0.00%", BLUE, YELLOW),
          ("β CAPM", "=Regresion!B7", "0.000", GREEN, None), ("ke CAPM", "=B4+B6*B5", "0.00%", BLACK, None),
          ("β del mercado en el modelo múltiple", "=Regresion!B18", "0.000", GREEN, None), ("ke con el β del modelo múltiple", "=B4+B8*B5", "0.00%", BLACK, None),
          ("Diferencia (puntos)", "=B9-B7", "0.00%", BLACK, None)]
    for i, (lab, f, fm, col, fill) in enumerate(cc):
        put(ws, f"A{4 + i}", lab, bold=lab.startswith("ke"))
        put(ws, f"B{4 + i}", f, col, fm, fill=fill, bold=lab.startswith("ke"))
    widths(ws, [52, 14])
    return wb


def ejercicios(wb, m):
    e = m["sectors"]["Energy"]
    mu = e["multi"]
    ws = wb.create_sheet("Ejercicios")
    title(ws, "Ejercicios tipo parcial (con respuesta)", "Números del sector Energía. Intenta primero sin mirar.")
    ex = [
        ("1. Valor p de un coeficiente", "En la regresión de Energía (n = 120, 6 regresores + intercepto), el coeficiente de la tasa BanRep es 0,0379 con error estándar de White 0,0128. ¿Valor p bilateral? (4 decimales)",
         [("Coeficiente", round(mu["b"][3], 4)), ("Error estándar", round(mu["se_w"][3], 4)), ("gl = n − k − 1", 113)], "=ROUND(_xlfn.T.DIST.2T(ABS(B{0}/B{1}),B{2}),4)",
         "Trampa: es bilateral (DISTR.T.2C) y con n − k − 1 grados de libertad, no n − 1."),
        ("2. R² ajustado", "R² = 0,6534 con n = 120 y 6 regresores. ¿R² ajustado? (4 decimales)", [("R²", round(mu["r2"], 4)), ("n", 120), ("k", 6)],
         "=ROUND(1-(1-B{0})*(B{1}-1)/(B{1}-B{2}-1),4)", "Trampa: el R² siempre sube al agregar variables; el ajustado castiga las que no aportan."),
        ("3. VIF", "Al regresar la tasa BanRep contra los otros 5 factores el R² es 0,3435. ¿VIF? (2 decimales)", [("R²_j", 0.3435)], "=ROUND(1/(1-B{0}),2)",
         "Trampa: el VIF usa el R² de X_j contra las otras X, no el R² del modelo. Regla: > 5 merece atención, > 10 es grave."),
        ("4. F parcial", "SSE del CAPM 0,5303; SSE del modelo con 5 factores macro 0,2290; n − k − 1 = 113. ¿F parcial? (2 decimales)",
         [("SSE restringido", round(e["capm"]["sse"], 4)), ("SSE completo", round(mu["sse"], 4)), ("q", 5), ("gl", 113)], "=ROUND(((B{0}-B{1})/B{2})/(B{1}/B{3}),2)",
         "Trampa: se divide por q (las restricciones), no por el total de regresores."),
        ("5. F global desde R²", "R² = 0,6534, k = 6, n = 120. ¿F de la tabla ANOVA? (2 decimales)", [("R²", round(mu["r2"], 4)), ("k", 6), ("n", 120)],
         "=ROUND((B{0}/B{1})/((1-B{0})/(B{2}-B{1}-1)),2)", "Trampa: el F global prueba que TODOS los β (sin el intercepto) son cero; un F alto no dice cuál importa."),
        ("6. Escenario", "β del Brent = 0,4289 y β de la tasa BanRep = 0,0379. Si el Brent cae 20% y BanRep sube 1 pp (lo demás fijo), ¿exceso de retorno esperado de Energía? (porcentaje, 2 decimales)",
         [("β Brent", round(mu["b"][6], 4)), ("Choque Brent", -0.2), ("β BanRep", round(mu["b"][3], 4)), ("Choque BanRep (pp)", 1)], "=ROUND(B{0}*B{1}+B{2}*B{3},4)",
         "Trampa: las tasas están en puntos porcentuales (1 = 100 pb) y los retornos en decimales."),
    ]
    header(ws, 4, ["Ejercicio", "Dato", "Valor"])
    r = 5
    for name, text, data, formula, trap in ex:
        put(ws, f"A{r}", name, bold=True, fill=SOFT)
        ws.merge_cells(f"A{r}:F{r}")
        r += 1
        put(ws, f"A{r}", text, wrap=True)
        ws.merge_cells(f"A{r}:F{r}")
        ws.row_dimensions[r].height = 46
        r += 1
        cells = []
        for lab, v in data:
            put(ws, f"A{r}", lab)
            put(ws, f"B{r}", v, BLUE, "0.0000" if isinstance(v, float) else "0")
            cells.append(r)
            r += 1
        put(ws, f"A{r}", "Respuesta", bold=True)
        put(ws, f"B{r}", formula.format(*cells), fmt="0.00%" if name.startswith("6") else "0.######", bold=True, fill=YELLOW)
        r += 1
        put(ws, f"A{r}", trap, wrap=True)
        font(ws[f"A{r}"], color="B3412E", italic=True)
        ws.merge_cells(f"A{r}:F{r}")
        ws.row_dimensions[r].height = 30
        r += 2
    widths(ws, [48, 16, 14, 14, 14, 14])


def teoria(m):
    e = m["sectors"]["Energy"]
    mu = e["multi"]
    wb = Workbook()
    ws = wb.active
    ws.title = "Mapa"
    title(ws, "Proyecto 87 · Regresión múltiple, CAPM y factores macro (teoría masticada)", "Probabilidad y Estadística · regresión lineal simple y múltiple, pruebas t y F, ANOVA, supuestos")
    rows(ws, 4, [
        ["Hoja", "Qué hay"],
        ["Conceptos", "CAPM como regresión simple, regresión múltiple, valor p, R² vs R² ajustado, ANOVA y F global, F parcial (modelos anidados), VIF, heterocedasticidad y errores de White, pruebas múltiples, prima de riesgo vs sensibilidad."],
        ["Analisis_de_datos", "Cómo correr la regresión con Datos > Análisis de datos > Regresión y cómo leer cada bloque de la salida."],
        ["Trampas", "Las confusiones típicas en parciales: significancia vs tamaño, R² vs R² ajustado, F global vs t individuales, VIF, White, unidades, causalidad."],
        ["Traductor", "Frases del enunciado → qué calcular → fórmula en Excel."],
        ["Excel_ES", "ESTIMACION.LINEAL, PENDIENTE, INTERSECCION.EJE, COEFICIENTE.R2, DISTR.T.2C, DISTR.F.CD, MINVERSA, MMULT, COEF.DE.CORREL."],
    ])
    styled_header(ws, 4)
    widths(ws, [20, 110])

    ws = wb.create_sheet("Conceptos")
    title(ws, "Conceptos con ejemplo vivo", "Celdas azules = resultados del sector Energía (120 meses). " + SRC)
    inp = (("R² CAPM", e["capm"]["r2"]), ("R² múltiple", mu["r2"]), ("n", 120), ("k (regresores)", 6), ("Coef. Brent", mu["b"][6]), ("EE clásico Brent", mu["se"][6]),
           ("EE White Brent", mu["se_w"][6]), ("SSE CAPM", e["capm"]["sse"]), ("SSE múltiple", mu["sse"]), ("R² de BanRep vs los otros X", 1 - 1 / m["vif"]["dBANREP"]))
    for i, (lab, v) in enumerate(inp):
        put(ws, f"A{4 + i}", lab)
        put(ws, f"B{4 + i}", round(float(v), 6), BLUE, "0.0000" if isinstance(v, float) else "0", fill=YELLOW)
    header(ws, 15, ["Concepto", "Qué es", "Fórmula", "En Excel (español)", "Resultado"])
    data = [
        ["CAPM como regresión", "Exceso del activo = α + β·exceso del mercado + ε. β mide el riesgo sistemático.", "β = Cov(R_i, R_m)/Var(R_m)", "Escribe: =PENDIENTE(Y;X)", "=B4"],
        ["R² ajustado", "R² penalizado por número de regresores: solo sube si la variable aporta más que el azar.", "1 − (1 − R²)(n − 1)/(n − k − 1)", "Escribe: =1-(1-R2)*(n-1)/(n-k-1)", "=1-(1-B5)*(B6-1)/(B6-B7-1)"],
        ["Estadístico t y valor p", "¿El coeficiente es distinto de cero? Bilateral con n − k − 1 gl.", "t = b/EE; p = 2·P(T > |t|)", "Escribe: =DISTR.T.2C(ABS(t);gl)", "=_xlfn.T.DIST.2T(ABS(B8/B10),B6-B7-1)"],
        ["F global (ANOVA)", "¿Algún regresor sirve? H0: todos los β = 0.", "F = (R²/k)/((1 − R²)/(n − k − 1))", "Escribe: =(R2/k)/((1-R2)/(n-k-1))", "=(B5/B7)/((1-B5)/(B6-B7-1))"],
        ["F parcial (modelos anidados)", "¿Un bloque de variables (los 5 macro) aporta sobre el CAPM?", "((SSE_r − SSE_c)/q)/(SSE_c/(n − k − 1))", "Escribe: =((SSEr-SSEc)/q)/(SSEc/gl)", "=((B11-B12)/5)/(B12/(B6-B7-1))"],
        ["VIF", "Cuánto se infla la varianza de b_j por la correlación de X_j con los otros X.", "VIF = 1/(1 − R²_j)", "Escribe: =1/(1-R2j)", "=1/(1-B13)"],
        ["Heterocedasticidad", "La varianza del error cambia con X (meses de crisis más ruidosos). Los b siguen insesgados, pero el EE clásico está mal.", "Var(ε_i) ≠ σ²", "Prueba de White: n·R² de e² contra X, X² y cruces", "=\"ver README\""],
        ["Errores de White (HC0)", "EE que no asumen varianza constante. Cambian las pruebas, no los coeficientes.", "(X'X)⁻¹ X' diag(e²) X (X'X)⁻¹", "Escribe: =MMULT(MMULT(MINVERSA(XtX);Relleno);MINVERSA(XtX))", "=B10/B9"],
        ["Pruebas múltiples", "Con 35 coeficientes macro y α = 5%, se esperan 1,75 'significativos' por azar.", "E[falsos] = m·α", "Escribe: =35*0,05", "=35*0.05"],
        ["Sensibilidad vs prima", "Que un factor mueva el retorno (β ≠ 0) no implica que pague una prima. El costo de capital solo sube con factores con prima.", "E[R] = Σ β_k λ_k", "—", "=\"Fama-MacBeth\""],
    ]
    for i, r_ in enumerate(data):
        rr = 16 + i
        for j, v in enumerate(r_):
            c = ws.cell(row=rr, column=1 + j, value=v)
            font(c, bold=(j == 0))
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.border = THIN
        ws.cell(row=rr, column=5).number_format = "0.0000"
    widths(ws, [28, 54, 32, 50, 12])

    ws = wb.create_sheet("Analisis_de_datos")
    title(ws, "Regresión con la herramienta Análisis de datos", "Activar: Archivo > Opciones > Complementos > Ir… > Herramientas para análisis")
    rows(ws, 4, [
        ["Paso", "Qué hacer"],
        ["1", "Datos > Análisis de datos > Regresión."],
        ["2", "Rango Y de entrada: la columna del sector (con el título). Rango X de entrada: las 6 columnas de factores, CONTIGUAS (con títulos). Marca Rótulos."],
        ["3", "Nivel de confianza 95%. Marca Residuos si quieres revisar e y e² (para la prueba de White o un gráfico de residuos)."],
        ["Salida: Estadísticas de la regresión", "Coeficiente de correlación múltiple (R), R², R² ajustado, error típico (s), observaciones."],
        ["Salida: ANÁLISIS DE VARIANZA", "Regresión / Residuos / Total con grados de libertad, suma de cuadrados, promedio de cuadrados, F y 'Valor crítico de F' (que en realidad es el valor p del F global)."],
        ["Salida: coeficientes", "Coeficientes, error típico, estadístico t, probabilidad (valor p bilateral), intervalos 95%."],
        ["Qué NO hace", "No calcula VIF ni errores robustos de White ni F parciales: se hacen con fórmulas (ver Esqueleto, hojas Regresion y White)."],
        ["CAPM", "Para el CAPM, repite con un solo X (el mercado). La F parcial compara las dos 'Suma de cuadrados' de Residuos."],
    ])
    styled_header(ws, 4)
    widths(ws, [32, 110])

    ws = wb.create_sheet("Trampas")
    title(ws, "Trampas de enunciado y cómo no caer", "Las que más aparecen en regresión")
    header(ws, 4, ["Trampa", "Cómo aparece", "Cómo detectarla", "Ejemplo", "Resultado"])
    rows(ws, 5, [
        ["R² sube siempre", "\"agregar los factores macro subió el R² de Materiales de 0,163 a 0,191, entonces sirven\"", "Compara el R² ajustado o haz la F parcial: en Materiales el ajustado BAJA.", "Cambio del R² ajustado (múltiple − CAPM)", f"={m['sectors']['Materials']['multi']['adj_r2']:.4f}-{m['sectors']['Materials']['capm']['adj_r2']:.4f}"],
        ["F global ≠ t individuales", "\"el F es enorme, todas las variables importan\"", "El F global puede venir solo del mercado. Mira cada t o la F parcial del bloque.", "—", "—"],
        ["White cambia el veredicto", "Financiero: la F parcial clásica da p = 0,016", "Con errores de White el bloque macro deja de ser significativo (p = 0,213).", "p clásico − p White", f"={m['sectors']['Financials']['partial_F_p']:.4f}-{m['sectors']['Financials']['robust_F_p']:.4f}"],
        ["Unidades", "Coeficiente de la tasa = 0,038", "Por cada punto porcentual (100 pb) de cambio en la tasa, el retorno cambia 3,8 puntos.", "Efecto de +25 pb", "=0.038*0.25"],
        ["Grados de libertad", "Usar n − 1 en el t de una regresión múltiple", "Es n − k − 1 (120 − 6 − 1 = 113).", "gl", "=120-6-1"],
        ["Pruebas múltiples", "\"6 coeficientes macro son significativos\"", "Con 35 pruebas al 5% se esperan 1,75 por azar.", "Esperados", "=35*0.05"],
        ["Correlación no es causalidad", "\"subir la tasa BanRep hace subir Energía\"", "Ambos reaccionan a la inflación y al petróleo; la regresión solo mide asociación.", "—", "—"],
    ], fmts=[None, None, None, None, "0.0000"])
    widths(ws, [28, 40, 56, 26, 12])

    ws = wb.create_sheet("Traductor")
    title(ws, "Traductor de palabras", "Del enunciado al cálculo")
    header(ws, 4, ["Frase en el enunciado", "Qué es", "En Excel (español)"])
    rows(ws, 5, [
        ["\"¿la variable es significativa?\"", "t y valor p del coeficiente", "DISTR.T.2C(ABS(b/EE);n-k-1)"],
        ["\"¿el modelo en conjunto es significativo?\"", "F global de la ANOVA", "DISTR.F.CD(F;k;n-k-1)"],
        ["\"¿el bloque de variables aporta?\"", "F parcial de modelos anidados", "((SSEr-SSEc)/q)/(SSEc/gl)"],
        ["\"multicolinealidad\"", "VIF por variable", "1/(1-R2j) o diagonal de MINVERSA(correlaciones)"],
        ["\"errores robustos\", \"heterocedasticidad\"", "Errores de White (HC0)", "sándwich con MMULT y MINVERSA"],
        ["\"porcentaje de la variación explicada\"", "R²", "COEFICIENTE.R2 o INDICE(ESTIMACION.LINEAL(...);3;1)"],
        ["\"sensibilidad a la tasa\"", "β del factor", "INDICE(ESTIMACION.LINEAL(...);1;columna)"],
    ])
    widths(ws, [44, 36, 52])

    ws = wb.create_sheet("Excel_ES")
    title(ws, "Funciones de Excel en español para este tema", "Separador ';'")
    header(ws, 4, ["Función (español)", "Sintaxis", "Qué devuelve", "Ejemplo", "Resultado"])
    rows(ws, 5, [
        ["ESTIMACION.LINEAL", "ESTIMACION.LINEAL(Y; X; VERDADERO; VERDADERO)", "Matriz 5 × (k+1): coeficientes (al revés), EE, R² y s, F y gl, SC reg y SC res", "—", "—"],
        ["PENDIENTE", "PENDIENTE(Y; X)", "β de una regresión simple", "—", "—"],
        ["INTERSECCION.EJE", "INTERSECCION.EJE(Y; X)", "α de una regresión simple", "—", "—"],
        ["COEFICIENTE.R2", "COEFICIENTE.R2(Y; X)", "R² de una regresión simple", "—", "—"],
        ["DISTR.T.2C", "DISTR.T.2C(|t|; gl)", "Valor p bilateral", "DISTR.T.2C(2;113)", "=_xlfn.T.DIST.2T(2,113)"],
        ["DISTR.F.CD", "DISTR.F.CD(F; gl1; gl2)", "Valor p de una prueba F", "DISTR.F.CD(3;5;113)", "=_xlfn.F.DIST.RT(3,5,113)"],
        ["MINVERSA", "MINVERSA(matriz)", "Inversa (fórmula matricial)", "—", "—"],
        ["MMULT", "MMULT(A; B)", "Producto de matrices", "—", "—"],
        ["COEF.DE.CORREL", "COEF.DE.CORREL(X1; X2)", "Correlación de Pearson", "—", "—"],
    ], fmts=[None, None, None, None, "0.0000"])
    widths(ws, [22, 46, 56, 22, 12])
    for s_ in wb.worksheets:
        s_.sheet_view.showGridLines = False
    return wb


def main():
    m = json.loads((ROOT / "outputs" / "metrics.json").read_text())
    p, _, _, _ = panel()
    XL.mkdir(exist_ok=True)
    teoria(m).save(XL / "87_Teoria_Regresion_Multiple.xlsx")
    wb = esqueleto(m, p)
    ejercicios(wb, m)
    for s in wb.worksheets:
        s.sheet_view.showGridLines = False
    wb.save(XL / "87_Esqueleto_Factores_Macro.xlsx")


if __name__ == "__main__":
    main()
