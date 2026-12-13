"""
Pipeline reprodutível de extração e análise dos agregados por bairro do Censo 2022 (IBGE)
para o município de Niterói (cód. 3303302), com foco no bairro do Sapê.

Entradas esperadas em data/raw/ (formato .zip ou .csv original do FTP do IBGE):
  - Agregados_por_bairros_basico_BR*.zip (ou .csv)
  - Agregados_por_bairros_alfabetizacao_BR*.zip (ou .csv)
  - Agregados_por_bairros_parentesco_BR*.zip (ou .csv)

Saídas geradas:
  - data/processed/ranking_bairros_niteroi.csv
  - data/processed/resumo_sape_vs_niteroi.csv
  - data/processed/mulheres_faixa_etaria_sape.csv
  - outputs/analfabetismo_mulheres_niteroi.png
"""

from pathlib import Path
import zipfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
OUTPUTS_DIR = BASE_DIR / "outputs"

CD_MUN_NITEROI = "3303302"
BAIRRO_ALVO = "sapê"


def load_ibge_table(prefix: str, raw_dir: Path) -> pd.DataFrame:
    """Lê um agregado do IBGE a partir de CSV ou ZIP em raw_dir."""
    csv_files = sorted(raw_dir.glob(f"{prefix}*.csv"))
    if csv_files:
        for enc in ("latin1", "utf-8", "cp1252"):
            try:
                return pd.read_csv(
                    csv_files[0], sep=";", dtype=str, encoding=enc, low_memory=False
                )
            except UnicodeDecodeError:
                continue
        raise ValueError(f"Não foi possível decodificar {csv_files[0]}")

    zip_files = sorted(raw_dir.glob(f"{prefix}*.zip"))
    if zip_files:
        with zipfile.ZipFile(zip_files[0], "r") as zf:
            csv_member = next(
                name for name in zf.namelist() if name.lower().endswith(".csv")
            )
            with zf.open(csv_member) as f:
                return pd.read_csv(
                    f, sep=";", dtype=str, encoding="latin1", low_memory=False
                )

    raise FileNotFoundError(
        f"Arquivo '{prefix}*.zip' ou '.csv' não encontrado em {raw_dir}."
    )


def calc_taxa(obj, cols_sabe: list[str], cols_nao: list[str]) -> tuple[int, int, float]:
    """Calcula total, não alfabetizados e taxa exata (%) de analfabetismo."""
    if isinstance(obj, pd.Series):
        sabe = sum(obj[c] for c in cols_sabe)
        nao = sum(obj[c] for c in cols_nao)
    else:
        sabe = obj[cols_sabe].sum().sum()
        nao = obj[cols_nao].sum().sum()
    total = sabe + nao
    taxa = (nao / total) * 100 if total > 0 else np.nan
    return int(total), int(nao), float(taxa)


def build_niteroi_dataset(raw_dir: Path) -> pd.DataFrame:
    """Filtra Niterói (3303302) e integra Básico, Alfabetização e Parentesco."""
    basico = load_ibge_table("Agregados_por_bairros_basico", raw_dir)
    alfab = load_ibge_table("Agregados_por_bairros_alfabetizacao", raw_dir)
    par = load_ibge_table("Agregados_por_bairros_parentesco", raw_dir)

    nit = (
        basico[basico["CD_MUN"] == CD_MUN_NITEROI]
        .merge(alfab.drop(columns=["NM_BAIRRO"]), on="CD_BAIRRO", how="left")
        .merge(par.drop(columns=["NM_BAIRRO"]), on="CD_BAIRRO", how="left")
    )

    num_cols = [c for c in nit.columns if c.startswith(("V", "v"))]
    nit[num_cols] = nit[num_cols].apply(
        lambda s: pd.to_numeric(s.str.replace(",", ".", regex=False), errors="coerce")
    )
    return nit


def export_ranking(nit: pd.DataFrame) -> pd.DataFrame:
    """Gera ranking dos 52 bairros de Niterói por analfabetismo feminino (15+)."""
    ranking = pd.DataFrame(
        {
            "cd_bairro": nit["CD_BAIRRO"],
            "bairro": nit["NM_BAIRRO"],
            "populacao_total": nit["v0001"].astype(int),
            "domicilios_ocupados": nit["v0007"].astype(int),
            "total_15_mais": (nit["V00900"] + nit["V00901"]).astype(int),
            "nao_alfab_15_mais": nit["V00901"].astype(int),
            "taxa_analfab_15_mais_pct": (
                nit["V00901"] / (nit["V00900"] + nit["V00901"]) * 100
            ).round(2),
            "mulheres_15_mais": (nit["V00914"] + nit["V00915"]).astype(int),
            "mulheres_nao_alfab_15_mais": nit["V00915"].astype(int),
            "taxa_analfab_mulheres_pct": (
                nit["V00915"] / (nit["V00914"] + nit["V00915"]) * 100
            ).round(2),
            "domicilios_resp_feminina": nit["V01063"].astype(int),
            "pct_domicilios_resp_feminina": (nit["V01063"] / nit["v0007"] * 100).round(2),
            "domicilios_maes_solo": nit["V01204"].astype(int),
            "pct_domicilios_maes_solo": (nit["V01204"] / nit["v0007"] * 100).round(2),
        }
    ).sort_values("taxa_analfab_mulheres_pct", ascending=False).reset_index(drop=True)

    ranking.insert(0, "rank_analfab_mulheres", ranking.index + 1)
    ranking.to_csv(PROCESSED_DIR / "ranking_bairros_niteroi.csv", index=False)
    return ranking


def export_resumo_sape(nit: pd.DataFrame) -> pd.DataFrame:
    """Exporta comparativo Sapê vs. Niterói vs. Icaraí."""
    sape = nit[nit["NM_BAIRRO"].str.strip().str.casefold() == BAIRRO_ALVO].iloc[0]
    icarai = nit[nit["NM_BAIRRO"].str.strip().str.casefold() == "icaraí"].iloc[0]

    grupos = [
        ("Analfabetismo geral (15+)", ["V00900"], ["V00901"]),
        ("Mulheres (15+)", ["V00914"], ["V00915"]),
        ("Homens (15+)", ["V00912"], ["V00913"]),
        ("População 60+", ["V00856"], ["V00857"]),
        ("Mulheres 60+", ["V00868"], ["V00869"]),
        ("Pessoas negras (15+)", ["V00904", "V00908"], ["V00905", "V00909"]),
        ("Pessoas brancas (15+)", ["V00902"], ["V00903"]),
        ("Pessoas pretas (60+)", ["V00892"], ["V00893"]),
        ("Pessoas brancas (60+)", ["V00890"], ["V00891"]),
        ("Mulheres negras (15+)*", ["V00928", "V00932"], ["V00929", "V00933"]),
        ("Mulheres brancas (15+)*", ["V00926"], ["V00927"]),
        ("Mulheres responsáveis pelo domicílio (15+)", ["V00988"], ["V00989"]),
    ]

    rows = []
    for nome, cs, cn in grupos:
        s_tot, s_nao, s_tx = calc_taxa(sape, cs, cn)
        _, _, n_tx = calc_taxa(nit, cs, cn)
        _, _, i_tx = calc_taxa(icarai, cs, cn)
        rows.append(
            {
                "indicador": nome,
                "sape_total": s_tot,
                "sape_nao_alfabetizados": s_nao,
                "sape_taxa_pct": round(s_tx, 2),
                "niteroi_taxa_pct": round(n_tx, 2),
                "icarai_taxa_pct": round(i_tx, 2),
                "razao_sape_niteroi": round(s_tx / n_tx, 2) if n_tx > 0 else np.nan,
            }
        )

    resumo = pd.DataFrame(rows)
    resumo.to_csv(PROCESSED_DIR / "resumo_sape_vs_niteroi.csv", index=False)
    return resumo


def export_faixas_mulheres_sape(nit: pd.DataFrame) -> pd.DataFrame:
    """Exporta distribuição granular por faixa etária das mulheres no Sapê."""
    sape = nit[nit["NM_BAIRRO"].str.strip().str.casefold() == BAIRRO_ALVO].iloc[0]
    faixas = [
        "15-19", "20-24", "25-29", "30-34", "35-39", "40-44",
        "45-49", "50-54", "55-59", "60-64", "65-69", "70-79", "80+",
    ]
    rows = []
    for i, faixa in enumerate(faixas):
        total = int(sape[f"V00{735 + i}"])
        alfab = int(sape[f"V00{839 + i}"])
        nao_alfab = total - alfab
        rows.append(
            {
                "faixa_etaria": faixa,
                "mulheres_total": total,
                "mulheres_alfabetizadas": alfab,
                "mulheres_nao_alfabetizadas": nao_alfab,
                "taxa_analfabetismo_pct": round((nao_alfab / total) * 100, 2) if total else 0.0,
            }
        )
    df_faixas = pd.DataFrame(rows)
    df_faixas.to_csv(PROCESSED_DIR / "mulheres_faixa_etaria_sape.csv", index=False)
    return df_faixas


def generate_chart(nit: pd.DataFrame, ranking: pd.DataFrame) -> None:
    """Gera gráfico horizontal destacando o Sapê frente aos piores bairros, média e Icaraí."""
    media_nit = nit["V00915"].sum() / (nit["V00914"].sum() + nit["V00915"].sum()) * 100
    top7 = ranking.head(7)[["bairro", "taxa_analfab_mulheres_pct"]].copy()
    icarai_row = ranking[ranking["bairro"] == "Icaraí"][["bairro", "taxa_analfab_mulheres_pct"]]

    plot_df = pd.concat(
        [
            top7,
            pd.DataFrame(
                [
                    {
                        "bairro": "Média de Niterói (52 bairros)",
                        "taxa_analfab_mulheres_pct": round(media_nit, 2),
                    }
                ]
            ),
            icarai_row,
        ],
        ignore_index=True,
    ).iloc[::-1]

    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    colors = [
        "#C85A32" if b == "Sapê" else ("#4A5553" if "Média" in b else "#0F3D3E")
        for b in plot_df["bairro"]
    ]
    bars = ax.barh(plot_df["bairro"], plot_df["taxa_analfab_mulheres_pct"], color=colors)

    for bar, val in zip(bars, plot_df["taxa_analfab_mulheres_pct"]):
        label = f"{val:.2f}%".replace(".", ",")
        ax.text(
            val + 0.12,
            bar.get_y() + bar.get_height() / 2,
            label,
            va="center",
            fontsize=9,
            color="#1A1F1E",
        )

    ax.set_xlim(0, plot_df["taxa_analfab_mulheres_pct"].max() + 1.3)
    ax.set_xlabel("Taxa de analfabetismo entre mulheres de 15+ anos (%)")
    ax.set_title(
        "Desigualdade intraurbana: analfabetismo feminino em Niterói (IBGE, Censo 2022)",
        fontweight="bold",
        pad=12,
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    fig.savefig(OUTPUTS_DIR / "analfabetismo_mulheres_niteroi.png", dpi=180)
    plt.close(fig)


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

    nit = build_niteroi_dataset(RAW_DIR)
    ranking = export_ranking(nit)
    resumo = export_resumo_sape(nit)
    export_faixas_mulheres_sape(nit)
    generate_chart(nit, ranking)

    sape = nit[nit["NM_BAIRRO"].str.strip().str.casefold() == BAIRRO_ALVO].iloc[0]
    print(f"Bairros processados em Niterói: {len(nit)}")
    print("\n=== Resumo Sapê vs. Niterói vs. Icaraí ===")
    print(resumo.to_string(index=False))
    print(
        f"\nDomicílios no Sapê: {int(sape['v0007'])} | "
        f"Chefia feminina: {int(sape['V01063'])} ({sape['V01063']/sape['v0007']*100:.2f}%) | "
        f"Mães solo: {int(sape['V01204'])} ({sape['V01204']/sape['v0007']*100:.2f}%)"
    )


if __name__ == "__main__":
    main()
