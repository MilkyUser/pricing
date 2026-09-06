import math
import numpy as np
import pandas as pd

from dataclasses import dataclass
from decimal import Decimal
from functools import cached_property
from typing import Union


PERIODO_TAXA_ANUAL = 252
BASIS_POINT = 1e-4
_Moeda = Union[float, Decimal] # adicionar outros


def read_ettj_pref_anbima(path):
    curva_df = pd.read_csv(
    path,
    encoding='cp1252',
    sep=';',
    decimal=',',
    thousands='.',
    skiprows=range(5),
    nrows=20,
    usecols=[0, 2]
    )
    """
    Carrega a Curva Zero (ETTJ Pré) exportada do site da ANBIMA.

    Parameters
    ----------
        path : str | Path
            Caminho para o arquivo CSV no formato ANBIMA.

    Returns
    -------
        pd.DataFrame
            DataFrame com os vértices e taxas ETTJ pré-fixadas em decimal.

    Examples
    --------
        >>> df = read_ettj_pref_anbima('CurvaZero_.csv')
        >>> df.head(2)
           VERTICES  ETTJ PREF
        0        21     0.1045
        1        42     0.1052
    """

    curva_df['ETTJ PREF'] /= 100 
    return curva_df

# Adapter
def linear_interp(ax, ay):
    return lambda x: np.interp(x, ax, ay)

# Adapter
def log_linear_interp(ax, ay):
    return lambda x: np.exp(
    np.interp(x, ax, np.log(ay))
    )

# perfumaria: implementar outras interps:
# SPLINE CÃšBICA
# PCHIP
# Akima


def fator_desconto(taxas, t, period=PERIODO_TAXA_ANUAL):
    return (1 + taxas)**(-t/period)


def interp(curva: pd.DataFrame, func: callable, x, axis_x=0, axis_y=1):

    # TODO: check pra não extrapolar

    return func(
    curva.iloc[:, axis_x],
    curva.iloc[:, axis_y]
    )(x)


class Curva:
    """
    Estrutura Termo da Taxa de Juros (ETTJ) e geradora de fatores de desconto.

    Esta classe padroniza a amostra discreta de uma curva spot de juros pré-fixados,
    pré-calcula os fatores de desconto correspondentes a cada vértice e disponibiliza 
    métodos de interpolação para prazos arbitrários em anos.

    Parameters
    ----------
    amostra_spot : pandas.DataFrame
        DataFrame contendo os dados brutos da curva. Deve possuir ao menos duas 
        colunas, onde a primeira representa os vértices em dias úteis e a segunda 
        representa a taxa spot ao ano em formato decimal (ex: 0.105 para 10,5%).
        Pode ser obtido diretamente do arquivo CSV exportado do site da ANBIMA via 
        a função `read_ettj_pref_anbima`. 

    Notes
    -----
    - A conversão de prazos em anos para dias úteis utiliza a constante de mercado 
      ``PERIODO_TAXA_ANUAL = 252``.
    - O método `__init__` renomeia as duas primeiras colunas para ``['VERTICES', 'ETTJ PREF']`` 
      e calcula automaticamente a coluna de fatores de desconto via a função `fator_desconto`.
    - A interpolação padrão adotada é a **log-linear** (`log_linear_interp`).
    """

    def __init__(self, amostra_spot: pd.DataFrame):
        self._amostra = amostra_spot.copy()
        self._amostra .columns = ["VERTICES", "ETTJ PREF"]
        self._amostra['FATOR DESC'] = fator_desconto(self._amostra.iloc[:,1], self._amostra.iloc[:, 0])

    @property
    def amostra(self):
        return self._amostra.copy()

    def fator_desconto(self, t_anos: float, func_interp: callable = log_linear_interp):
        return interp(self._amostra[['VERTICES', 'FATOR DESC']], func_interp, t_anos*PERIODO_TAXA_ANUAL)

    def  spot(self, t_anos: float, func_interp: callable = log_linear_interp):
        return interp(self._amostra[['VERTICES', 'ETTJ PREF']], func_interp, t_anos*PERIODO_TAXA_ANUAL)


@dataclass(frozen=True)
class TituloPref:
    """
    Representa um título de renda fixa pré-fixado (com ou sem cupons periódicos).

    Esta classe armazena as características contratuais do título, realiza a 
    geração de seus fluxos de caixa (cashflows) e fornece métodos para precificação 
    (PV, YTM) e análise de risco/sensibilidade (Durations, DV01).
    
    Parameters
    ----------
    vf : Decimal
        Valor de face (valor nominal) do título a ser pago no vencimento (ex: R$ 1000.00).
    vencimento : float
        Prazo remanescente até o vencimento expresso em anos (ex: 2.5 para 2 anos e meio).
    cupom_aa : float, optional
        Taxa de cupom anual acordada em formato decimal (ex: 0.10 para 10% a.a.). 
        O valor padrão é 0 (título *zero cupom* / *bullet*).
    frequencia : float, optional
        Frequência de pagamento dos cupons por ano (ex: 2 para semestral, 1 para anual, 12 para mensal). 
        O valor padrão é 0.
    """

    vf: Decimal       # Moeda
    vencimento: float # representa tempo em anos. A ser convertido pra algum objeto mais aderente
    cupom_aa: float = 0  # yield ao ano
    frequencia: float = 0 # pagamentos/ano

    def __post_init__(self):

        if self.vf <= 0:
            raise ValueError("Valor de face deve ser positivo.")

        if self.vencimento <= 0:
            raise ValueError("Vencimento deve ser positivo.")

        if self.cupom_aa < 0:
            raise ValueError("Cupom anual não pode ser negativo.")

        if self.cupom_aa > 0 and self.frequencia <= 0:
            raise ValueError("Título com cupom precisa ter frequência positiva.")

        if self.cupom_aa == 0 and self.frequencia == 0:
            return # bullet puro, sem cupom

        _n_cupons = self.vencimento * self.frequencia

        # TODO parametrizar tolerÃ¢ncias
        if not math.isclose(_n_cupons, round(_n_cupons), rel_tol=1e-9, abs_tol=1e-9):
            raise ValueError(
            "Vencimento incompatível com a frequência de cupons. "
            "Esta versão não suporta stub."
            )

    @property
    def n_cupons(self):
        return round(self.vencimento * self.frequencia)

    @property
    def taxa_cupom_periodo(self):
        return (1 + self.cupom_aa) ** (1/self.frequencia) - 1

    @cached_property
    def cashflows(self) -> pd.DataFrame:
    
        _cashflows = pd.DataFrame(
            [
            [self.vencimento, self.vf]
            ],
            columns=['prazo_anos', 'fluxo']
        )
        if self.cupom_aa > 0:
            cupons = pd.DataFrame(
            [
                (p, self.vf * self.taxa_cupom_periodo) for p in np.linspace(1/self.frequencia, self.vencimento, self.n_cupons)
            ],
            columns=['prazo_anos', 'fluxo']
            )
            _cashflows = pd.concat([cupons, _cashflows]) 

        return _cashflows.groupby('prazo_anos', as_index=False)['fluxo'].sum()

    # TODO cachear metodos por id do objeto curva 
    def pv(self, curva: Curva):
        descontos = self.cashflows['prazo_anos'].map(curva.fator_desconto) 
        return (self.cashflows['fluxo'] * descontos).sum()

    def pv_taxa(self, taxa: float):
        descontos = (1 + taxa) ** (-self.cashflows['prazo_anos'])
        return (self.cashflows['fluxo'] * descontos).sum()

    def ytm(self, pv: _Moeda, tolerancia=1e-8):
        lim_inferior = 0.0
        lim_superior = 1.0

        while self.pv_taxa(lim_superior) > pv:
            lim_superior *= 2

        while lim_superior - lim_inferior > tolerancia:
            mid = (lim_inferior + lim_superior) / 2

            if self.pv_taxa(mid) > pv:
                lim_inferior = mid

            else:
                lim_superior = mid

        return (lim_inferior + lim_superior) / 2

    def duration_fisher_weil(self, curva):
        descontos = self.cashflows['prazo_anos'].map(curva.fator_desconto)
        return (self.cashflows['prazo_anos'] * self.cashflows['fluxo'] * descontos).sum() / self.pv(curva)

    def duration_macaulay(self, pv):
        descontos = (1 + self.ytm(pv)) ** (-self.cashflows['prazo_anos'])
        return (self.cashflows['prazo_anos'] * self.cashflows['fluxo'] * descontos).sum() / pv 

    def duration_modificada(self, pv):
        return self.duration_macaulay(pv) / (1 + self.ytm(pv))

    def dv01(self, pv):
        return self.duration_modificada(pv) * pv * BASIS_POINT
    

curva_csv_path = 'CurvaZero_.csv'
