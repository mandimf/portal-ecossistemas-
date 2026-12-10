import hmac
import json
import os
import re
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from urllib.request import urlopen

import pandas as pd
import streamlit as st
from fpdf import FPDF

# =============================================================================
# [MÓDULO: config.py] CONFIGURAÇÃO, LOGOS, LINKS EXTERNOS E BASE OFICIAL
# =============================================================================
LOGO_FULL_CANDIDATES = ["logo_cfs.jpg", "logo_cfs.png"]
LOGO_ICON_CANDIDATES = ["logo_cfs_icon.jpg", "logo_cfs_icon.png"]


def _resolver_arquivo(candidatos: List[str]) -> Optional[str]:
    for caminho in candidatos:
        if os.path.exists(caminho):
            return caminho
    return None


PAGE_ICON = _resolver_arquivo(LOGO_ICON_CANDIDATES) or "🌐"

st.set_page_config(
    page_title="Portal Comercial & Técnico — CFS",
    page_icon=PAGE_ICON,
    layout="wide",
)

# Links externos (cole aqui as URLs oficiais de CRM e BI)
EXTERNAL_LINKS: Dict[str, str] = {
    "crm": "",
    "bi": "",
}

ESTUFA_TARIFA_BRL = 269.00

# Base Oficial Atual (6 Produtos)
FT_CATALOG: List[Dict[str, Any]] = [
    {
        "id": "FT-01",
        "categoria": "AnOx Tradicionais",
        "produto": "Xtendra 560 Líquido",
        "estado": "Líquido",
        "garantias": "BHA: 15,00% | BHT: 15,00% | Etoxiquim: 10,00%",
        "ativos": ["BHA", "BHT", "Etoxiquim"],
        "ppm_por_kg_ton": {"BHA": 150.0, "BHT": 150.0, "Etoxiquim": 100.0},
        "composicao": "BHA, BHT, Etoxiquim, veículo lipídico estabilizado",
    },
    {
        "id": "FT-02",
        "categoria": "AnOx Tradicionais",
        "produto": "Xtendra 515 Pó",
        "estado": "Pó",
        "garantias": "BHA: 8,00% | BHT: 12,00% | TBHQ: 6,00%",
        "ativos": ["BHA", "BHT", "TBHQ"],
        "ppm_por_kg_ton": {"BHA": 80.0, "BHT": 120.0, "TBHQ": 60.0},
        "composicao": "BHA, BHT, TBHQ, carreador mineral inerte",
    },
    {
        "id": "FT-03",
        "categoria": "AnOx Naturais",
        "produto": "Nasure OX Líquido",
        "estado": "Líquido",
        "garantias": "Tocoferóis: 20,00% | Ácido Cítrico: 2,00%",
        "ativos": ["Tocoferóis", "Ácido Cítrico"],
        "ppm_por_kg_ton": {"Tocoferóis": 200.0, "Ácido Cítrico": 20.0},
        "composicao": "Tocoferóis naturais concentrados e sinergista cítrico",
    },
    {
        "id": "FT-04",
        "categoria": "Novamold",
        "produto": "Novamold Dry Líquido",
        "estado": "Líquido",
        "garantias": "Ácido Propiônico: 55,00% | Ácido Fórmico: 15,00%",
        "ativos": ["Ácido Propiônico", "Ácido Fórmico"],
        "ppm_por_kg_ton": {"Ácido Propiônico": 550.0, "Ácido Fórmico": 150.0},
        "composicao": "Blend tamponado de ácidos orgânicos de cadeia curta",
    },
    {
        "id": "FT-05",
        "categoria": "Dresbond",
        "produto": "Dresbond Plus Pó",
        "estado": "Pó",
        "garantias": "Etoxiquim: 5,00% | BHT: 5,00%",
        "ativos": ["Etoxiquim", "BHT"],
        "ppm_por_kg_ton": {"Etoxiquim": 50.0, "BHT": 50.0},
        "composicao": "Complexo de adsorção e proteção oxidativa",
    },
    {
        "id": "FT-06",
        "categoria": "Salplus",
        "produto": "Salplus Liquid",
        "estado": "Líquido",
        "garantias": "Ácido Fórmico: 45,00% | Ácido Propiônico: 18,00%",
        "ativos": ["Ácido Fórmico", "Ácido Propiônico"],
        "ppm_por_kg_ton": {"Ácido Fórmico": 450.0, "Ácido Propiônico": 180.0},
        "composicao": "Solução sinérgica de ácidos orgânicos para controle microbiano",
    },
]

# 20 Análises Oficiais SBRF-PD-006
ANALYSES_20: List[Dict[str, Any]] = [
    {"id": "peroxido", "short": "Peróxido", "name": "Índice de Peróxido", "price": 74.43},
    {"id": "acidez", "short": "Acidez", "name": "Índice de Acidez", "price": 35.14},
    {"id": "anisidina", "short": "Anisidina", "name": "Anisidina", "price": 167.57},
    {"id": "rancimat", "short": "Rancimat", "name": "Rancimat", "price": 900.00},
    {"id": "oxipres", "short": "Oxipres", "name": "Oxipres", "price": 926.66},
    {"id": "aw", "short": "aW", "name": "Atividade de Água (aW)", "price": 66.15},
    {"id": "umidade", "short": "Umidade", "name": "Teor de Umidade", "price": 28.93},
    {"id": "bha", "short": "BHA", "name": "BHA", "price": 513.87},
    {"id": "bht", "short": "BHT", "name": "BHT", "price": 513.87},
    {"id": "etoxiquim", "short": "Etoxiquim", "name": "Etoxiquim", "price": 513.87},
    {"id": "tbhq", "short": "TBHQ", "name": "TBHQ", "price": 513.87},
    {"id": "propil", "short": "Propilgalato", "name": "Propilgalato", "price": 500.00},
    {"id": "formal", "short": "Formaldeído", "name": "Formaldeído", "price": 570.97},
    {"id": "tocoferois", "short": "Tocoferóis", "name": "Tocoferóis", "price": 647.76},
    {"id": "ac_sorbico", "short": "Ác. Sórbico", "name": "Ác. Sórbico", "price": 355.76},
    {"id": "ac_prop", "short": "Ác. Propiônico", "name": "Ác. Propiônico", "price": 285.51},
    {"id": "ac_formico", "short": "Ác. Fórmico", "name": "Ác. Fórmico", "price": 285.51},
    {"id": "salmonela", "short": "Salmonela", "name": "Pesquisa Salmonela", "price": 248.07},
    {"id": "entero", "short": "Entero", "name": "Contagem Entero", "price": 124.04},
    {"id": "bolores", "short": "Bolores", "name": "Contagem Bolores", "price": 108.28},
]

PRODUTOS_NOMES = [p["produto"] for p in FT_CATALOG]
MAPA_FT = {p["produto"]: p for p in FT_CATALOG}


# =============================================================================
# [MÓDULO: domain.py] FORMATAÇÃO BR, PARSER, PTAX BCB E CÁLCULOS
# =============================================================================
def fmt_br(valor: float, casas: int = 2) -> str:
    val = 0.0 if pd.isna(valor) else float(valor)
    texto = f"{val:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def parse_numero_br(texto: Any, padrao: float = 0.0, minimo: float = 0.0) -> float:
    if texto is None:
        return max(float(padrao), float(minimo))
    limpo = re.sub(r"[^\d,.-]", "", str(texto).strip())
    if not limpo:
        return max(float(padrao), float(minimo))
    if "," in limpo:
        limpo = limpo.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+", limpo):
        limpo = limpo.replace(".", "")
    elif limpo.count(".") > 1:
        limpo = limpo.replace(".", "")
    try:
        val = float(limpo)
        if pd.isna(val) or val in (float("inf"), float("-inf")):
            return max(float(padrao), float(minimo))
        return max(val, float(minimo))
    except ValueError:
        return max(float(padrao), float(minimo))


@st.cache_data(ttl=1800, show_spinner=False)
def buscar_ptax_bcb() -> Tuple[Optional[float], str]:
    """Consulta a última PTAX venda oficial na API pública Olinda do Banco Central do Brasil."""
    try:
        fim = date.today()
        inicio = fim - timedelta(days=10)
        url = (
            "https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/"
            f"CotacaoDolarPeriodo(dataInicial=@dataInicial,dataFinalCotacao=@dataFinalCotacao)"
            f"?@dataInicial='{inicio.strftime('%m-%d-%Y')}'"
            f"&@dataFinalCotacao='{fim.strftime('%m-%d-%Y')}'&$top=100&$format=json"
        )
        with urlopen(url, timeout=6) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        lista = payload.get("value", [])
        if not lista:
            return None, "Sem cotação recente"
        ultima = lista[-1]
        venda = float(ultima.get("cotacaoVenda", 0.0))
        dt_ref = str(ultima.get("dataHoraCotacao", "")).split(" ")[0]
        if venda > 0:
            return venda, f"PTAX BCB ({dt_ref})"
        return None, "Cotação inválida"
    except Exception:
        return None, "Manual (offline)"


def calcular_volumes_ecossistema(eco_key: str, params: Dict[str, float]) -> Dict[str, float]:
    if eco_key == "fabrica_racao":
        return {
            "Aves": max(0.0, float(params.get("vol_aves", 0.0))),
            "Suínos": max(0.0, float(params.get("vol_suinos", 0.0))),
            "Ruminantes": max(0.0, float(params.get("vol_ruminantes", 0.0))),
            "Pet": max(0.0, float(params.get("vol_pet", 0.0))),
        }
    if eco_key == "avicultura":
        aves_mes = max(0.0, float(params.get("aves_dia", 0.0))) * max(0.0, float(params.get("dias_mes", 0.0)))
        racao_ton = (aves_mes * max(0.0, float(params.get("consumo_ave", 0.0)))) / 1000.0
        mp_ton = (
            (aves_mes * max(0.0, float(params.get("peso_ave", 0.0))))
            * (max(0.0, float(params.get("rend_mp", 0.0))) / 100.0)
        ) / 1000.0
        return {
            "Fábrica de Ração": racao_ton,
            "Matéria-Prima FFO": mp_ton,
            "Farinha de Vísceras (FV)": mp_ton * (max(0.0, float(params.get("rend_fv", 0.0))) / 100.0),
            "Farinha de Penas (FPS)": mp_ton * (max(0.0, float(params.get("rend_fps", 0.0))) / 100.0),
            "Óleo de Frango": mp_ton * (max(0.0, float(params.get("rend_oleo", 0.0))) / 100.0),
        }
    if eco_key == "ffo_bovinos":
        mp = max(0.0, float(params.get("mp_bov", 0.0)))
        return {
            "Matéria-Prima Bovina": mp,
            "Farinha de Carne e Ossos (FCO)": mp * (max(0.0, float(params.get("rend_fco", 0.0))) / 100.0),
            "Sebo Bovino": mp * (max(0.0, float(params.get("rend_sebo", 0.0))) / 100.0),
        }
    mp = max(0.0, float(params.get("mp_sui", 0.0)))
    return {
        "Matéria-Prima Suína": mp,
        "Farinha Suína": mp * (max(0.0, float(params.get("rend_far_sui", 0.0))) / 100.0),
        "Gordura Suína": mp * (max(0.0, float(params.get("rend_gord_sui", 0.0))) / 100.0),
    }


def calcular_entrega_ppm(produto_nome: str, dosagem_kg_ton: float) -> str:
    ft = MAPA_FT.get(produto_nome)
    if not ft:
        return "Sem garantia declarada"
    dose = max(0.0, float(dosagem_kg_ton or 0.0))
    partes = [f"{mol}: {fmt_br(dose * fator, 1)} ppm" for mol, fator in ft["ppm_por_kg_ton"].items()]
    return " | ".join(partes)


# =============================================================================
# [MÓDULO: pdf_builder.py] PROPOSTA COMERCIAL PDF (PADRÃO CFS)
# =============================================================================
def pdf_safe(texto: Any) -> str:
    s = str(texto or "").replace("—", "-").replace("–", "-").replace("•", "-")
    return s.encode("latin-1", "replace").decode("latin-1")


class PropostaCFSPDF(FPDF):
    def footer(self) -> None:
        self.set_y(-18)
        self.set_draw_color(210, 215, 220)
        self.line(15, self.get_y(), 195, self.get_y())
        self.ln(3)
        self.set_font("Helvetica", "B", 8)
        self.set_text_color(100, 110, 120)
        self.cell(0, 5, "BRINGING SCIENCE TO EVERYDAY LIFE", align="C", ln=0)


def gerar_pdf_orcamento(
    consultor: str,
    cliente: str,
    cnpj: str,
    contato: str,
    incoterm: str,
    destino: str,
    pagamento: str,
    validade_str: str,
    obs_gerais: str,
    ptax: float,
    itens: List[Dict[str, Any]],
) -> bytes:
    pdf = PropostaCFSPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=24)
    pdf.set_margins(15, 14, 15)
    pdf.add_page()

    pdf.set_xy(15, 14)
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(124, 45, 18)
    pdf.cell(115, 8, pdf_safe("Proposta Comercial"), ln=1)

    pdf.set_x(15)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(90, 95, 105)
    pdf.cell(
        115,
        5,
        pdf_safe(f"Emissão: {datetime.now().strftime('%d/%m/%Y')} | PTAX ref.: R$ {fmt_br(ptax, 4)}"),
        ln=0,
    )

    logo_path = _resolver_arquivo(LOGO_FULL_CANDIDATES)
    logo_ok = False
    if logo_path:
        try:
            pdf.image(logo_path, x=150, y=11, w=45)
            logo_ok = True
        except Exception:
            logo_ok = False

    if not logo_ok:
        pdf.set_xy(125, 15)
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_text_color(242, 133, 0)
        pdf.cell(70, 6, "CFS  Camlin Fine Sciences", align="R", ln=0)

    pdf.set_draw_color(255, 126, 0)
    pdf.set_line_width(0.7)
    pdf.line(15, 31, 195, 31)
    pdf.set_y(36)

    y_info = pdf.get_y()
    pdf.set_xy(15, y_info)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(242, 133, 0)
    pdf.cell(85, 5, "FORNECEDOR", ln=1)
    pdf.set_x(15)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(30, 30, 30)
    pdf.cell(85, 5, pdf_safe(consultor or "Consultor CFS"), ln=1)
    y_forn = pdf.get_y()

    pdf.set_xy(105, y_info)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(242, 133, 0)
    pdf.cell(90, 5, "CLIENTE", ln=1)
    pdf.set_x(105)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(30, 30, 30)
    pdf.cell(90, 5, pdf_safe(cliente or "Não especificado"), ln=1)
    pdf.set_x(105)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(80, 80, 80)
    meta = [x for x in [f"A/C: {contato}" if contato.strip() else "", f"CNPJ: {cnpj}" if cnpj.strip() else ""] if x]
    pdf.multi_cell(90, 4.5, pdf_safe(" | ".join(meta) or "-"))
    y_cli = pdf.get_y()

    pdf.set_y(max(y_forn, y_cli) + 8)

    headers = ["Produto / Descrição", "Qtd. (kg)", f"Preço {incoterm}", "Subtotal (US$)", "Subtotal (BRL)", "Observação"]
    widths = [46, 22, 26, 26, 28, 32]
    aligns = ["L", "R", "R", "R", "R", "L"]

    pdf.set_fill_color(242, 133, 0)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 8.5)
    for h, w, al in zip(headers, widths, aligns):
        pdf.cell(w, 8, pdf_safe(h), border=0, align=al, fill=True)
    pdf.ln()

    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(30, 30, 30)
    pdf.set_draw_color(220, 225, 230)

    tot_usd = 0.0
    for idx_r, it in enumerate(itens):
        qtd = float(it.get("qtd_kg", 0.0))
        preco = float(it.get("preco_usd", 0.0))
        sub_usd = qtd * preco
        sub_brl = sub_usd * ptax
        tot_usd += sub_usd

        vals = [
            it.get("produto", ""),
            f"{fmt_br(qtd, 0)}",
            f"US$ {fmt_br(preco, 2)}",
            f"US$ {fmt_br(sub_usd, 2)}",
            f"R$ {fmt_br(sub_brl, 2)}",
            it.get("obs", "") or "-",
        ]
        if idx_r % 2 == 1:
            pdf.set_fill_color(255, 243, 224)
            fill = True
        else:
            fill = False
        for v_txt, w, al in zip(vals, widths, aligns):
            pdf.cell(w, 7.5, pdf_safe(v_txt), border="B", align=al, fill=fill)
        pdf.ln()

    pdf.set_font("Helvetica", "B", 9)
    pdf.set_fill_color(255, 237, 213)
    pdf.cell(94, 8, pdf_safe("TOTAL MENSAL ESTIMADO"), border=0, align="L", fill=True)
    pdf.cell(26, 8, pdf_safe(f"US$ {fmt_br(tot_usd, 2)}"), border=0, align="R", fill=True)
    pdf.cell(28, 8, pdf_safe(f"R$ {fmt_br(tot_usd * ptax, 2)}"), border=0, align="R", fill=True)
    pdf.cell(32, 8, "", border=0, align="L", fill=True)
    pdf.ln(12)

    pdf.set_font("Helvetica", "B", 9.5)
    pdf.set_text_color(124, 45, 18)
    pdf.cell(0, 6, pdf_safe("Condições Comerciais"), ln=1)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(30, 30, 30)
    inc_full = f"{incoterm} - {destino}" if destino.strip() else incoterm
    pdf.cell(0, 5.5, pdf_safe(f"Incoterm: {inc_full} | Pagamento: {pagamento} | Validade: {validade_str}"), ln=1)
    if obs_gerais.strip():
        pdf.ln(2)
        pdf.multi_cell(0, 4.5, pdf_safe(f"Observações: {obs_gerais.strip()}"))

    saida = pdf.output()
    return bytes(saida) if isinstance(saida, (bytes, bytearray)) else saida.encode("latin-1")


# =============================================================================
# [MÓDULO: ui_components.py] ESTILOS, INPUTS BR (ZERO EM BRANCO) E CABEÇALHO
# =============================================================================
def aplicar_estilos_css() -> None:
    st.markdown(
        """
        <style>
        .cfs-header {
            background: linear-gradient(135deg, #FF7E00 0%, #FF7518 55%, #F28500 100%);
            border-radius: 14px;
            padding: 14px 20px;
            margin-bottom: 14px;
            color: #FFFFFF;
            box-shadow: 0 6px 18px rgba(255, 126, 0, 0.22);
        }
        .cfs-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-top: 4px solid #FF7E00;
            border-radius: 14px;
            padding: 18px 18px 14px 18px;
            min-height: 130px;
            box-shadow: 0 2px 8px rgba(30, 41, 59, 0.05);
            margin-bottom: 10px;
        }
        .cfs-card-ft { border-top-color: #0D9488; }
        .cfs-card-lab { border-top-color: #1E293B; }
        .cfs-card-quote { border-top-color: #D97706; }
        .cfs-card-crm { border-top-color: #2563EB; }
        .cfs-card-bi { border-top-color: #7C3AED; }
        .cfs-card-title {
            font-size: 1.1rem;
            font-weight: 800;
            color: #0F172A;
            margin-bottom: 6px;
        }
        .cfs-card-desc {
            font-size: 0.88rem;
            color: #475569;
            line-height: 1.4;
        }
        div.stButton > button[kind="primary"],
        div.stDownloadButton > button[kind="primary"] {
            background: linear-gradient(135deg, #FF7E00 0%, #F28500 100%);
            border: 1px solid #F28500;
            color: #FFFFFF;
            font-weight: 700;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _formatar_ao_sair_numero(
    txt_key: str,
    casas: int,
    minimo: float,
    vazio_inicial: bool,
    padrao_valor: float,
) -> None:
    atual_txt = str(st.session_state.get(txt_key, "") or "").strip()
    if atual_txt == "":
        st.session_state[txt_key] = "" if vazio_inicial else fmt_br(max(float(padrao_valor), minimo), casas)
        return
    padrao_calc = 0.0 if vazio_inicial else float(padrao_valor)
    val = parse_numero_br(atual_txt, padrao=padrao_calc, minimo=minimo)
    if vazio_inicial and val == 0.0:
        st.session_state[txt_key] = ""
    else:
        st.session_state[txt_key] = fmt_br(val, casas)


def input_numero_br(
    label: str,
    valor_atual: float,
    key: str,
    casas: int = 2,
    minimo: float = 0.0,
    placeholder: str = "",
    vazio_inicial: bool = True,
) -> float:
    txt_key = f"_txt_{key}"
    if txt_key not in st.session_state:
        if vazio_inicial and float(valor_atual) == 0.0:
            st.session_state[txt_key] = ""
        else:
            st.session_state[txt_key] = fmt_br(float(valor_atual), casas)
    ph = placeholder or fmt_br(0.0, casas)
    digitado = st.text_input(
        label,
        key=txt_key,
        placeholder=ph,
        on_change=_formatar_ao_sair_numero,
        args=(txt_key, casas, minimo, vazio_inicial, float(valor_atual)),
    )
    return parse_numero_br(digitado, padrao=0.0 if vazio_inicial else float(valor_atual), minimo=minimo)


def renderizar_cabecalho_cfs() -> None:
    logo_path = _resolver_arquivo(LOGO_FULL_CANDIDATES)
    c_logo, c_title = st.columns([1.4, 4.6], vertical_alignment="center")
    with c_logo:
        if logo_path:
            st.image(logo_path, width=190)
        else:
            st.markdown("<h3 style='color:#FF7E00; margin:0;'>CFS</h3>", unsafe_allow_html=True)
    with c_title:
        st.markdown(
            "<div class='cfs-header'><h2 style='margin:0; font-size:1.35rem;'>Portal Comercial &amp; Técnico CFS</h2></div>",
            unsafe_allow_html=True,
        )


def renderizar_barra_ptax() -> None:
    c1, c2, c3 = st.columns([1.8, 1.2, 3.0], vertical_alignment="bottom")
    with c1:
        st.session_state.ptax_rate = input_numero_br(
            "PTAX Venda (USD → BRL):",
            float(st.session_state.ptax_rate),
            key="global_ptax_in",
            casas=4,
            minimo=1.0,
            vazio_inicial=False,
        )
    with c2:
        if st.button("🔄 PTAX BCB", use_container_width=True):
            buscar_ptax_bcb.clear()
            val, status = buscar_ptax_bcb()
            if val:
                st.session_state.ptax_rate = val
                st.session_state["_txt_global_ptax_in"] = fmt_br(val, 4)
            st.session_state.ptax_status = status
            st.rerun()
    with c3:
        st.caption(f"Status câmbio: **{st.session_state.ptax_status}**")
    st.markdown("---")


# =============================================================================
# [MÓDULO: views.py] HUB, CALCULADORAS, CONSULTA FT, LAB E ORÇAMENTO
# =============================================================================
def inicializar_sessao() -> None:
    if "view_ativa" not in st.session_state:
        st.session_state.view_ativa = "portal"
    if "ptax_rate" not in st.session_state:
        val, status = buscar_ptax_bcb()
        st.session_state.ptax_rate = val if val else 5.75
        st.session_state.ptax_status = status
    if "ptax_status" not in st.session_state:
        st.session_state.ptax_status = "Manual"

    if "eco_params" not in st.session_state:
        st.session_state.eco_params = {
            "fabrica_racao": {"vol_aves": 2000.0, "vol_suinos": 2500.0, "vol_ruminantes": 1500.0, "vol_pet": 800.0},
            "avicultura": {
                "aves_dia": 50000.0,
                "dias_mes": 25.0,
                "consumo_ave": 5.0,
                "peso_ave": 3.0,
                "rend_mp": 30.0,
                "rend_fv": 25.0,
                "rend_fps": 10.0,
                "rend_oleo": 12.67,
            },
            "ffo_bovinos": {"mp_bov": 3500.0, "rend_fco": 26.0, "rend_sebo": 14.0},
            "ffo_suinos": {"mp_sui": 2800.0, "rend_far_sui": 24.0, "rend_gord_sui": 15.0},
        }

    if "eco_cestas" not in st.session_state:
        st.session_state.eco_cestas = {
            "fabrica_racao": [
                {"id": 1, "matriz": "Aves", "produto": PRODUTOS_NOMES[0], "dosagem": 0.400, "preco_usd": 14.50, "share": 100},
                {"id": 2, "matriz": "Suínos", "produto": PRODUTOS_NOMES[3], "dosagem": 2.000, "preco_usd": 3.85, "share": 60},
            ],
            "avicultura": [
                {"id": 3, "matriz": "Farinha de Vísceras (FV)", "produto": PRODUTOS_NOMES[0], "dosagem": 0.500, "preco_usd": 15.00, "share": 100},
                {"id": 4, "matriz": "Óleo de Frango", "produto": PRODUTOS_NOMES[2], "dosagem": 1.000, "preco_usd": 18.00, "share": 80},
            ],
            "ffo_bovinos": [
                {"id": 5, "matriz": "Farinha de Carne e Ossos (FCO)", "produto": PRODUTOS_NOMES[4], "dosagem": 0.600, "preco_usd": 12.50, "share": 100},
            ],
            "ffo_suinos": [
                {"id": 6, "matriz": "Farinha Suína", "produto": PRODUTOS_NOMES[4], "dosagem": 0.550, "preco_usd": 12.90, "share": 100},
            ],
        }
    if "eco_next_id" not in st.session_state:
        st.session_state.eco_next_id = 20

    if "lab_df" not in st.session_state:
        cols_base = ["Matriz", "Descrição", "Lote", "Produto CFS", "Dosagem"] + [a["short"] for a in ANALYSES_20]
        linhas = []
        for _ in range(5):
            row = {"Matriz": "Farinha / Ração", "Descrição": "", "Lote": "", "Produto CFS": "", "Dosagem": ""}
            for a in ANALYSES_20:
                row[a["short"]] = False
            linhas.append(row)
        st.session_state.lab_df = pd.DataFrame(linhas, columns=cols_base)

    if "quote_itens" not in st.session_state:
        st.session_state.quote_itens = [
            {"id": 1, "produto": PRODUTOS_NOMES[0], "qtd_kg": 1000.0, "preco_usd": 15.00, "obs": ""},
        ]
    if "quote_next_id" not in st.session_state:
        st.session_state.quote_next_id = 2


def _navegar(view: str) -> None:
    st.session_state.view_ativa = view


def _render_botao_link_externo(label: str, chave_link: str) -> None:
    url = EXTERNAL_LINKS.get(chave_link, "").strip()
    if url:
        st.link_button(label, url, use_container_width=True)
    else:
        if st.button(label, key=f"btn_ext_{chave_link}", use_container_width=True):
            st.warning(f"Link externo do {chave_link.upper()} ainda não configurado em EXTERNAL_LINKS.")


def renderizar_portal_hub() -> None:
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            "<div class='cfs-card'><div class='cfs-card-title'>🧮 Calculadoras</div>"
            "<div class='cfs-card-desc'>Fábrica de Ração, Avicultura, FFO Bovinos e FFO Suínos.</div></div>",
            unsafe_allow_html=True,
        )
        st.button("Abrir Calculadoras ➡️", type="primary", use_container_width=True, on_click=_navegar, args=("calculadoras",))

    with c2:
        st.markdown(
            "<div class='cfs-card cfs-card-ft'><div class='cfs-card-title'>📄 Consulta de FTs</div>"
            "<div class='cfs-card-desc'>Filtre por categoria, estado físico, ativo e simule ppm.</div></div>",
            unsafe_allow_html=True,
        )
        st.button("Abrir Consulta de FTs ➡️", type="primary", use_container_width=True, on_click=_navegar, args=("consulta_ft",))

    with c3:
        st.markdown(
            "<div class='cfs-card cfs-card-lab'><div class='cfs-card-title'>🔬 Requisição de Análises</div>"
            "<div class='cfs-card-desc'>Formulário de solicitação de análises LabSuporte.</div></div>",
            unsafe_allow_html=True,
        )
        st.button("Abrir Requisição Lab ➡️", use_container_width=True, on_click=_navegar, args=("requisicao_lab",))

    c4, c5, c6 = st.columns(3)
    with c4:
        st.markdown(
            "<div class='cfs-card cfs-card-quote'><div class='cfs-card-title'>💼 Gerar Orçamento</div>"
            "<div class='cfs-card-desc'>Gerar proposta comercial</div></div>",
            unsafe_allow_html=True,
        )
        st.button("Abrir Gerador de Orçamento ➡️", type="primary", use_container_width=True, on_click=_navegar, args=("orcamento",))

    with c5:
        st.markdown(
            "<div class='cfs-card cfs-card-crm'><div class='cfs-card-title'>📇 CRM</div>"
            "<div class='cfs-card-desc'>Cadastro e histórico de clientes</div></div>",
            unsafe_allow_html=True,
        )
        _render_botao_link_externo("Abrir CRM ↗", "crm")

    with c6:
        st.markdown(
            "<div class='cfs-card cfs-card-bi'><div class='cfs-card-title'>📊 BI</div>"
            "<div class='cfs-card-desc'>Painel de indicadores comerciais e carteira.</div></div>",
            unsafe_allow_html=True,
        )
        _render_botao_link_externo("Abrir BI ↗", "bi")


def renderizar_calculadoras() -> None:
    st.subheader("🧮 Calculadoras")
    opcoes_calc = {
        "fabrica_racao": "🏭 Fábrica de Ração",
        "avicultura": "🐔 Avicultura",
        "ffo_bovinos": "🐂 FFO Bovinos",
        "ffo_suinos": "🐷 FFO Suínos",
    }
    eco_key = st.radio(
        "Calculadora:",
        options=list(opcoes_calc.keys()),
        format_func=lambda k: opcoes_calc[k],
        horizontal=True,
        label_visibility="collapsed",
        key="calc_sub_radio",
    )

    params = st.session_state.eco_params[eco_key]
    st.markdown("#### ⚙️ Volumes & Rendimentos")

    if eco_key == "fabrica_racao":
        p1, p2, p3, p4 = st.columns(4)
        params["vol_aves"] = p1.text_input("Aves (ton/mês)", value=fmt_br(params["vol_aves"], 0), key="p_fr_aves")
        params["vol_aves"] = parse_numero_br(params["vol_aves"])
        params["vol_suinos"] = parse_numero_br(p2.text_input("Suínos (ton/mês)", value=fmt_br(params["vol_suinos"], 0), key="p_fr_sui"))
        params["vol_ruminantes"] = parse_numero_br(p3.text_input("Ruminantes (ton/mês)", value=fmt_br(params["vol_ruminantes"], 0), key="p_fr_rum"))
        params["vol_pet"] = parse_numero_br(p4.text_input("Pet (ton/mês)", value=fmt_br(params["vol_pet"], 0), key="p_fr_pet"))
    elif eco_key == "avicultura":
        p1, p2, p3, p4 = st.columns(4)
        params["aves_dia"] = parse_numero_br(p1.text_input("Abate Diário (aves/dia)", value=fmt_br(params["aves_dia"], 0), key="p_av_dia"))
        params["dias_mes"] = parse_numero_br(p2.text_input("Dias / Mês", value=fmt_br(params["dias_mes"], 0), key="p_av_dm"))
        params["consumo_ave"] = parse_numero_br(p3.text_input("Consumo Ração/Ave (kg)", value=fmt_br(params["consumo_ave"], 2), key="p_av_ca"))
        params["peso_ave"] = parse_numero_br(p4.text_input("Peso Vivo Médio (kg)", value=fmt_br(params["peso_ave"], 2), key="p_av_pa"))
        p5, p6, p7, p8 = st.columns(4)
        params["rend_mp"] = parse_numero_br(p5.text_input("Rend. MP s/ PV (%)", value=fmt_br(params["rend_mp"], 2), key="p_av_rmp"))
        params["rend_fv"] = parse_numero_br(p6.text_input("Rend. FV s/ MP (%)", value=fmt_br(params["rend_fv"], 2), key="p_av_rfv"))
        params["rend_fps"] = parse_numero_br(p7.text_input("Rend. FPS s/ MP (%)", value=fmt_br(params["rend_fps"], 2), key="p_av_rfps"))
        params["rend_oleo"] = parse_numero_br(p8.text_input("Rend. Óleo s/ MP (%)", value=fmt_br(params["rend_oleo"], 2), key="p_av_rol"))
    elif eco_key == "ffo_bovinos":
        p1, p2, p3 = st.columns(3)
        params["mp_bov"] = parse_numero_br(p1.text_input("MP Bovina (ton/mês)", value=fmt_br(params["mp_bov"], 1), key="p_bov_mp"))
        params["rend_fco"] = parse_numero_br(p2.text_input("Rend. FCO (%)", value=fmt_br(params["rend_fco"], 2), key="p_bov_fco"))
        params["rend_sebo"] = parse_numero_br(p3.text_input("Rend. Sebo (%)", value=fmt_br(params["rend_sebo"], 2), key="p_bov_sebo"))
    else:
        p1, p2, p3 = st.columns(3)
        params["mp_sui"] = parse_numero_br(p1.text_input("MP Suína (ton/mês)", value=fmt_br(params["mp_sui"], 1), key="p_sui_mp"))
        params["rend_far_sui"] = parse_numero_br(p2.text_input("Rend. Farinha (%)", value=fmt_br(params["rend_far_sui"], 2), key="p_sui_far"))
        params["rend_gord_sui"] = parse_numero_br(p3.text_input("Rend. Gordura (%)", value=fmt_br(params["rend_gord_sui"], 2), key="p_sui_gord"))

    volumes = calcular_volumes_ecossistema(eco_key, params)
    cols_v = st.columns(len(volumes))
    for i, (nome_m, val_m) in enumerate(volumes.items()):
        cols_v[i].metric(nome_m, f"{fmt_br(val_m, 1)} ton/mês")

    st.markdown("---")
    st.markdown("#### 🛒 Cesta & Faturamento (US$)")

    cesta = st.session_state.eco_cestas[eco_key]
    lista_mat = list(volumes.keys())
    remover_ids: List[int] = []
    tot_kg = 0.0
    tot_usd = 0.0

    for idx, item in enumerate(cesta):
        c1, c2, c3, c4, c5 = st.columns([2.2, 2.4, 1.4, 1.4, 0.6])
        with c1:
            mat_idx = lista_mat.index(item["matriz"]) if item["matriz"] in lista_mat else 0
            item["matriz"] = st.selectbox(f"Matriz #{idx + 1}", options=lista_mat, index=mat_idx, key=f"c_{eco_key}_m_{item['id']}")
        with c2:
            p_idx = PRODUTOS_NOMES.index(item["produto"]) if item["produto"] in PRODUTOS_NOMES else 0
            item["produto"] = st.selectbox(f"Produto #{idx + 1}", options=PRODUTOS_NOMES, index=p_idx, key=f"c_{eco_key}_p_{item['id']}")
        with c3:
            item["dosagem"] = input_numero_br(f"kg/ton #{idx + 1}", float(item["dosagem"]), key=f"c_{eco_key}_d_{item['id']}", casas=3)
        with c4:
            item["preco_usd"] = input_numero_br(f"US$/kg #{idx + 1}", float(item["preco_usd"]), key=f"c_{eco_key}_pr_{item['id']}", casas=2)
        with c5:
            st.write("")
            st.write("")
            if len(cesta) > 1 and st.button("🗑️", key=f"c_{eco_key}_del_{item['id']}", use_container_width=True):
                remover_ids.append(item["id"])

        vol_base = float(volumes.get(item["matriz"], 0.0))
        cs1, cs2 = st.columns([2.5, 3.5], vertical_alignment="center")
        with cs1:
            item["share"] = st.slider(
                f"Share % (#{idx + 1})",
                min_value=10,
                max_value=100,
                value=int(item.get("share", 100)),
                step=10,
                key=f"c_{eco_key}_sh_{item['id']}",
            )
        vol_share_ton = vol_base * (int(item["share"]) / 100.0)
        consumo_kg = vol_share_ton * float(item["dosagem"])
        rec_usd = consumo_kg * float(item["preco_usd"])
        tot_kg += consumo_kg
        tot_usd += rec_usd

        with cs2:
            st.caption(
                f"📊 **Matriz tratada:** {fmt_br(vol_share_ton, 1)} ton (de {fmt_br(vol_base, 1)} ton = {int(item['share'])}%) | "
                f"**Produto:** {fmt_br(consumo_kg, 1)} kg/mês | **Receita:** US$ {fmt_br(rec_usd, 2)}/mês  \n"
                f"🧪 **Entrega:** {calcular_entrega_ppm(item['produto'], float(item['dosagem']))}"
            )
        st.markdown("---")

    if remover_ids:
        st.session_state.eco_cestas[eco_key] = [it for it in cesta if it["id"] not in remover_ids]
        st.rerun()

    if st.button("➕ Adicionar Linha", key=f"add_c_{eco_key}"):
        st.session_state.eco_cestas[eco_key].append(
            {
                "id": st.session_state.eco_next_id,
                "matriz": lista_mat[0],
                "produto": PRODUTOS_NOMES[0],
                "dosagem": 0.0,
                "preco_usd": 0.0,
                "share": 100,
            }
        )
        st.session_state.eco_next_id += 1
        st.rerun()

    ptax = float(st.session_state.ptax_rate)
    r1, r2, r3 = st.columns(3)
    r1.metric("Consumo Produto (c/ Share)", f"{fmt_br(tot_kg, 1)} kg/mês")
    r2.metric("Faturamento Mensal (US$)", f"US$ {fmt_br(tot_usd, 2)}", delta=f"R$ {fmt_br(tot_usd * ptax, 2)}")
    r3.metric("Potencial Anual (US$)", f"US$ {fmt_br(tot_usd * 12.0, 2)}")


def renderizar_consulta_ft() -> None:
    st.subheader("📄 Consulta de FTs")
    df_ft = pd.DataFrame(FT_CATALOG)

    cats_disp = sorted(df_ft["categoria"].unique().tolist())
    est_disp = sorted(df_ft["estado"].unique().tolist())
    ativos_disp = sorted({a for lst in df_ft["ativos"] for a in lst})

    f1, f2, f3 = st.columns(3)
    with f1:
        f_cat = st.multiselect("Categoria / Linha:", options=cats_disp, default=[], placeholder="Selecione uma ou mais categorias...")
    with f2:
        f_est = st.multiselect("Estado Físico:", options=est_disp, default=est_disp)
    with f3:
        f_atv = st.multiselect("Princípio Ativo (Match Exato):", options=ativos_disp, default=[])

    if not f_cat:
        st.info("Selecione ao menos uma **Categoria / Linha** acima para exibir os produtos.")
    else:
        df_view = df_ft[df_ft["categoria"].isin(f_cat) & df_ft["estado"].isin(f_est)]
        if f_atv:
            df_view = df_view[df_view["ativos"].apply(lambda lst: all(a in lst for a in f_atv))]
        if df_view.empty:
            st.warning("Nenhum produto encontrado com os filtros selecionados.")
        else:
            st.dataframe(
                df_view[["categoria", "produto", "estado", "garantias", "composicao"]].rename(
                    columns={
                        "categoria": "Categoria",
                        "produto": "Produto",
                        "estado": "Estado Físico",
                        "garantias": "Garantias Declaradas",
                        "composicao": "Composição",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )

    st.markdown("---")
    st.subheader("🧪 Simulador de Entrega (ppm)")
    s1, s2, s3 = st.columns([2.5, 1.5, 3.5])
    with s1:
        prod_sel = st.selectbox("Produto CFS:", options=PRODUTOS_NOMES, key="ft_sim_p")
    with s2:
        dose_sim = input_numero_br("Dosagem (kg/ton):", 1.00, key="ft_sim_d", casas=2, vazio_inicial=False)
    with s3:
        st.info(f"**{prod_sel}** ({MAPA_FT[prod_sel]['estado']})  \n**Entrega:** {calcular_entrega_ppm(prod_sel, dose_sim)}")


def renderizar_requisicao_lab() -> None:
    st.subheader("🔬 Requisição de Análises (SBRF-PD-006)")

    m1, m2, m3 = st.columns(3)
    with m1:
        modalidade = st.selectbox("Modalidade:", options=["Pontual (T0)", "Shelf Life Convencional", "Shelf Life Acelerado (Estufa)"])
    with m2:
        intervalo = st.selectbox("Intervalo (Dias):", options=[15, 30, 60], index=1, disabled=(modalidade != "Shelf Life Convencional"))
    with m3:
        tempos = st.number_input("Qtd. de Tempos (2–8):", min_value=2, max_value=8, value=5, disabled=(modalidade == "Pontual (T0)"))

    n_tempos = 1 if modalidade == "Pontual (T0)" else int(tempos)
    eh_acelerado = modalidade == "Shelf Life Acelerado (Estufa)"

    editado = st.data_editor(
        st.session_state.lab_df,
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
        key="lab_editor",
    )
    st.session_state.lab_df = editado

    shorts = [a["short"] for a in ANALYSES_20]
    ativas_mask = (
        editado["Descrição"].astype(str).str.strip().ne("")
        | editado["Lote"].astype(str).str.strip().ne("")
        | editado[shorts].any(axis=1)
    )
    df_ativas = editado[ativas_mask]
    qtd_amostras = len(df_ativas)

    custo_analises = 0.0
    resumo_custos = []
    for a in ANALYSES_20:
        marcadas = int(df_ativas[a["short"]].sum()) if qtd_amostras > 0 else 0
        det = marcadas * n_tempos
        sub = det * float(a["price"])
        custo_analises += sub
        if det > 0:
            resumo_custos.append({"Análise": a["name"], "Preço/Am.": f"R$ {fmt_br(a['price'], 2)}", "Determ.": det, "Subtotal": f"R$ {fmt_br(sub, 2)}"})

    unidades_estufa = sum((n_tempos - m) * qtd_amostras for m in range(1, n_tempos)) if (eh_acelerado and qtd_amostras > 0) else 0
    custo_estufa = unidades_estufa * ESTUFA_TARIFA_BRL
    total_geral = custo_analises + custo_estufa

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Tempos Efetivos", str(n_tempos))
    k2.metric("Subtotal Análises", f"R$ {fmt_br(custo_analises, 2)}")
    k3.metric("Estufa (Am. × Mês)", f"R$ {fmt_br(custo_estufa, 2)}", delta=f"{unidades_estufa} un.")
    k4.metric("Total Estimado", f"R$ {fmt_br(total_geral, 2)}")

    if resumo_custos:
        st.dataframe(pd.DataFrame(resumo_custos), use_container_width=True, hide_index=True)

    payload_json = {
        "formulario": "SBRF-PD-006",
        "modalidade": modalidade,
        "intervalo_dias": intervalo if modalidade == "Shelf Life Convencional" else (30 if eh_acelerado else 0),
        "tempos_efetivos": n_tempos,
        "amostras_ativas": qtd_amostras,
        "unidades_estufa_amostra_mes": unidades_estufa,
        "custo_analises_brl": round(custo_analises, 2),
        "custo_estufa_brl": round(custo_estufa, 2),
        "custo_total_brl": round(total_geral, 2),
    }
    st.download_button(
        "⬇️ Baixar JSON (SBRF-PD-006)",
        data=json.dumps(payload_json, indent=2, ensure_ascii=False).encode("utf-8"),
        file_name=f"requisicao_lab_{datetime.now().strftime('%Y%m%d_%H%M')}.json",
        mime="application/json",
    )


def renderizar_gerar_orcamento() -> None:
    st.subheader("💼 Gerar Orçamento")
    c1, c2, c3, c4 = st.columns(4)
    cli_nome = c1.text_input("Cliente / Empresa:", placeholder="Ex.: Agroindustrial Brasil Ltda", key="q_cli")
    cli_cnpj = c2.text_input("CNPJ:", placeholder="00.000.000/0001-00", key="q_cnpj")
    cli_ac = c3.text_input("Responsável (A/C):", placeholder="Ex.: Thiago Soares", key="q_ac")
    cons_nome = c4.text_input("Consultor CFS:", placeholder="Nome do consultor", key="q_cons")

    c5, c6, c7, c8 = st.columns(4)
    incoterm = c5.selectbox("Incoterm:", options=["CIF", "FOB"], key="q_inc")
    destino = c6.text_input("Destino (Cidade/UF):", placeholder="Ex.: Belo Horizonte/MG", key="q_dest")
    pagamento = c7.text_input("Pagamento:", value="30 dias", key="q_pag")
    validade = c8.date_input("Validade:", value=date.today() + timedelta(days=30), format="DD/MM/YYYY", key="q_val")

    obs_gerais = st.text_input("Observações Gerais:", placeholder="Ex.: Faturamento em BRL pela PTAX venda do dia anterior.", key="q_obs")

    st.markdown("---")
    remover: List[int] = []
    for idx, it in enumerate(st.session_state.quote_itens):
        q1, q2, q3, q4, q5 = st.columns([2.6, 1.4, 1.4, 2.2, 0.6])
        p_idx = PRODUTOS_NOMES.index(it["produto"]) if it["produto"] in PRODUTOS_NOMES else 0
        it["produto"] = q1.selectbox(f"Produto #{idx + 1}", options=PRODUTOS_NOMES, index=p_idx, key=f"qi_p_{it['id']}")
        it["qtd_kg"] = input_numero_br(f"Qtd. (kg) #{idx + 1}", float(it["qtd_kg"]), key=f"qi_q_{it['id']}", casas=0)
        it["preco_usd"] = input_numero_br(f"US$/kg #{idx + 1}", float(it["preco_usd"]), key=f"qi_pr_{it['id']}", casas=2)
        it["obs"] = q4.text_input(f"Obs. #{idx + 1}", value=str(it.get("obs", "")), placeholder="Embalagem / aplicação", key=f"qi_o_{it['id']}")
        with q5:
            st.write("")
            st.write("")
            if len(st.session_state.quote_itens) > 1 and st.button("🗑️", key=f"qi_del_{it['id']}", use_container_width=True):
                remover.append(it["id"])

    if remover:
        st.session_state.quote_itens = [x for x in st.session_state.quote_itens if x["id"] not in remover]
        st.rerun()

    if st.button("➕ Adicionar Produto", key="q_add_btn"):
        st.session_state.quote_itens.append(
            {"id": st.session_state.quote_next_id, "produto": PRODUTOS_NOMES[0], "qtd_kg": 0.0, "preco_usd": 0.0, "obs": ""}
        )
        st.session_state.quote_next_id += 1
        st.rerun()

    ptax = float(st.session_state.ptax_rate)
    tot_usd = sum(float(x["qtd_kg"]) * float(x["preco_usd"]) for x in st.session_state.quote_itens)
    m1, m2 = st.columns(2)
    m1.metric("Total Mensal (US$)", f"US$ {fmt_br(tot_usd, 2)}")
    m2.metric("Total Mensal (BRL PTAX)", f"R$ {fmt_br(tot_usd * ptax, 2)}")

    pdf_bytes = gerar_pdf_orcamento(
        consultor=cons_nome,
        cliente=cli_nome,
        cnpj=cli_cnpj,
        contato=cli_ac,
        incoterm=incoterm,
        destino=destino,
        pagamento=pagamento,
        validade_str=validade.strftime("%d/%m/%Y"),
        obs_gerais=obs_gerais,
        ptax=ptax,
        itens=st.session_state.quote_itens,
    )
    nome_arq = (cli_nome or "cliente").strip().replace(" ", "_")
    st.download_button(
        "⬇️ Baixar Proposta Comercial (.PDF)",
        data=pdf_bytes,
        file_name=f"Proposta_CFS_{nome_arq}_{datetime.now().strftime('%Y%m%d')}.pdf",
        mime="application/pdf",
        type="primary",
    )


# =============================================================================
# [MÓDULO: app.py] AUTENTICAÇÃO (INALTERADA) E ROTEADOR
# =============================================================================
def obter_senha_app() -> str:
    try:
        return str(st.secrets.get("APP_PASSWORD", "cfs2026"))
    except Exception:
        return "cfs2026"


def autenticar_usuario() -> bool:
    if "autenticado" not in st.session_state:
        st.session_state.autenticado = False
    if st.session_state.autenticado:
        return True

    st.title("🔒 Autenticação Restrita")
    st.markdown("Insira a senha de acesso para utilizar o Portal Comercial CFS.")
    senha_digitada = st.text_input("Senha de Acesso:", type="password")
    if st.button("Entrar", type="primary"):
        if hmac.compare_digest(senha_digitada, obter_senha_app()):
            st.session_state.autenticado = True
            st.rerun()
        else:
            st.error("Senha incorreta. Verifique e tente novamente.")
    return False


def main() -> None:
    aplicar_estilos_css()
    renderizar_cabecalho_cfs()

    if not autenticar_usuario():
        return

    inicializar_sessao()

    with st.sidebar:
        st.header("🌐 Portal CFS")
        nav_opts = {
            "portal": "🏠 Início",
            "calculadoras": "🧮 Calculadoras",
            "consulta_ft": "📄 Consulta de FTs",
            "requisicao_lab": "🔬 Requisição de Análises",
            "orcamento": "💼 Gerar Orçamento",
        }
        chaves = list(nav_opts.keys())
        idx_atual = chaves.index(st.session_state.view_ativa) if st.session_state.view_ativa in chaves else 0
        sel = st.radio("Navegação:", options=chaves, format_func=lambda k: nav_opts[k], index=idx_atual, label_visibility="collapsed")
        if sel != st.session_state.view_ativa:
            st.session_state.view_ativa = sel
            st.rerun()

        st.markdown("---")
        _render_botao_link_externo("📇 CRM ↗", "crm")
        _render_botao_link_externo("📊 BI ↗", "bi")

    renderizar_barra_ptax()

    if st.session_state.view_ativa != "portal":
        if st.button("⬅️ Voltar ao Início"):
            st.session_state.view_ativa = "portal"
            st.rerun()

    if st.session_state.view_ativa == "portal":
        renderizar_portal_hub()
    elif st.session_state.view_ativa == "calculadoras":
        renderizar_calculadoras()
    elif st.session_state.view_ativa == "consulta_ft":
        renderizar_consulta_ft()
    elif st.session_state.view_ativa == "requisicao_lab":
        renderizar_requisicao_lab()
    elif st.session_state.view_ativa == "orcamento":
        renderizar_gerar_orcamento()


if __name__ == "__main__":
    main()