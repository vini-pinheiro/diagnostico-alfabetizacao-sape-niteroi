# Diagnóstico Territorial de Alfabetização — Sapê, Niterói (Censo 2022)

Pipeline em Python para extração, auditoria e visualização dos dados oficiais de **alfabetização** e **composição domiciliar** do bairro do **Sapê** em comparação aos 52 bairros de **Niterói (RJ)**, utilizando os Agregados por Bairros do **Censo Demográfico 2022 (IBGE)**.

Este repositório sustenta com dados públicos reprodutíveis a proposta de alfabetização popular, letramento funcional e rede de apoio para mulheres no Sapê (IFRJ Campus Niterói / Hackathon).

## Principais achados (Censo 2022 — IBGE)

| Indicador | Sapê (absoluto) | Sapê (%) | Niterói — 52 bairros (%) | Icaraí (%) | Razão Sapê / Niterói |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Analfabetismo geral (15+ anos) | 194 / 5.249 | **3,70%** *(8º de 52)* | 1,62% | 0,20% | 2,28x |
| Mulheres não alfabetizadas (15+ anos) | 104 / 2.810 | **3,70%** *(7º de 52)* | 1,57% | 0,15% | 2,36x |
| População 60+ não alfabetizada | 116 / 1.122 | **10,34%** | 2,87% | 0,19% | 3,60x |
| Pessoas negras 15+ não alfabetizadas | 141 / 3.256 | **4,33%** | 2,40% | 0,33% | 1,81x |
| Pessoas pretas 60+ não alfabetizadas | 32 / 187 | **17,11%** | 5,61% | 1,72% | 3,05x |
| Mulheres responsáveis pelo domicílio 15+ não alfab. | 42 / 1.306 | **3,22%** | 1,65% | 0,10% | 1,95x |
| Domicílios chefiados por mulheres | 1.326 / 2.374 | **55,86%** | 53,63% | 55,06% | 1,04x |
| Domicílios chefiados por mães solo (`V01204`) | 383 / 2.374 | **16,13%** *(16º de 52)* | 13,94% | 11,88% | 1,16x |

![Analfabetismo feminino em Niterói](outputs/analfabetismo_mulheres_niteroi.png)

## Estrutura do repositório

```text
diagnostico-alfabetizacao-sape-niteroi/
├── data/
│   ├── raw/                  # Ignorado no Git (colocar aqui os 3 ZIPs/CSVs do IBGE)
│   └── processed/            # CSVs leves gerados para Niterói e Sapê
│       ├── ranking_bairros_niteroi.csv
│       ├── resumo_sape_vs_niteroi.csv
│       └── mulheres_faixa_etaria_sape.csv
├── outputs/
│   └── analfabetismo_mulheres_niteroi.png
├── src/
│   └── analise_sape_censo2022.py
├── .gitignore
├── requirements.txt
└── README.md
```

## Notas metodológicas (transparência)

1. **Critério declaratório do IBGE:** O Censo classifica como alfabetizada a pessoa que declara saber ler e escrever um bilhete simples (sem aplicação de teste prático). Por isso, no diagnóstico completo do projeto, esses dados são complementados pelo **INAF 2024** (29% de analfabetismo funcional no Brasil e 16% entre jovens de 15–29 anos).
2. **Sigilo estatístico nos recortes finos:** Nos agregados do Censo 2022, o IBGE suprime/zera ocorrências de `1` e `2` em cruzamentos desagregados. Por isso, a soma de mulheres não alfabetizadas por cor/raça (`V00927`, `V00929`, `V00933`) representa um piso conservador frente ao total consolidado de 104 mulheres (`V00915`).
3. **Variáveis utilizadas:** Consolidados diretos `V00856`–`V00989` (Alfabetização), faixas etárias granulares `V00735`–`V00747` vs. `V00839`–`V00851` (Mulheres por faixa etária), `v0001`/`v0007` (Básico) e `V01063`/`V01204` (Parentesco).

## Como reproduzir

1. Baixe os três arquivos `.zip` oficiais no FTP do IBGE (`Agregados_por_Bairro_csv/`):
   - https://ftp.ibge.gov.br/Censos/Censo_Demografico_2022/Agregados_por_Setores_Censitarios/Agregados_por_Bairro_csv/
   - Coloque `Agregados_por_bairros_basico_BR*.zip`, `Agregados_por_bairros_alfabetizacao_BR*.zip` e `Agregados_por_bairros_parentesco_BR*.zip` dentro de `data/raw/`.
2. Instale as dependências e execute o pipeline:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python src/analise_sape_censo2022.py
```

Os resultados já processados também estão versionados em `data/processed/` e `outputs/` para consulta direta.
