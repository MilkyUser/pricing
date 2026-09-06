# ui.py
import curva
import plotly.graph_objects as go
import plotly.io as pio
import ipywidgets as widgets

from IPython.display import display, clear_output


pio.renderers.default = "notebook"

# Estilos CSS
DASH_STYLE = """
<style>
.rf-root { font-family: Arial, sans-serif; }
.rf-section-title { margin: 0 0 8px 0; font-size: 16px; font-weight:700; color: #263238; }
.rf-card-row { display: grid; grid-template-columns: repeat(4,minmax(120px, 1fr)); gap: 10px; width: 100%; }
.rf-metric-card { border: 1px solid #d9e1e8; border-radius: 10px;padding: 12px 14px; background: #ffffff; box-shadow: 0 1px 2px rgba(0,0,0,0.04); }
.rf-metric-label { font-size: 12px; color: #607d8b; text-transform: uppercase; letter-spacing: .04em; }
.rf-metric-value { margin-top: 5px; font-size: 22px; font-weight: 700; color: #102a43; }
.rf-subtle { color: #78909c; font-size: 12px; }
.rf-scroll-table { max-height: 260px; overflow-y: auto; overflow-x: auto; border: 1px solid #d9e1e8; border-radius: 10px; background: #ffffff; padding: 8px; }
.rf-scroll-table table { width: 100%; border-collapse: collapse; font-size: 13px; }
.rf-scroll-table th { position: sticky; top: 0; background: #f5f7fa; z-index: 1; }
.rf-scroll-table th, .rf-scroll-table td { padding: 7px 9px; border-bottom: 1px solid #eef2f6; text-align: right; }
.rf-scroll-table th:first-child, .rf-scroll-table td:first-child { text-align: left; }
</style>
"""

# Formatadores
def fmt_moeda(x):
    return f'R$ {x:,.2f}'.replace(',', 'X').replace('.',',').replace('X', '.')

def fmt_pct(x):
    return f'{x:.2%}'.replace('.', ',')

def fig_to_output(out, build_fig):
    with out:
        clear_output(wait=True)
        display(build_fig())

def metricas_html(pv, ytm, dur_fw, dur_mac, dur_mod, dv01):
    return f"""
    {DASH_STYLE}
    <div class="rf-root">
    <div class="rf-section-title">Métricas</div>
    <div class="rf-card-row">
        <div class="rf-metric-card"><div class="rf-metric-label">PV curva</div><div class="rf-metric-value">{fmt_moeda(pv)}</div></div>
        <div class="rf-metric-card"><div class="rf-metric-label">YTM a.a.</div><div class="rf-metric-value">{fmt_pct(ytm)}</div></div>
        <div class="rf-metric-card"><div class="rf-metric-label">Duration F-W</div><div class="rf-metric-value">{dur_fw:.4f}</div><div class="rf-subtle">Macaulay: {dur_mac:.4f} | Mod.: {dur_mod:.4f}</div></div>
        <div class="rf-metric-card"><div class="rf-metric-label">DV01</div><div class="rf-metric-value">{fmt_moeda(dv01)}</div></div>
    </div>
    </div>
    """

def tabela_html(df):
    out = df.copy()
    for col in out.columns:
        if col in {'fluxo', 'desconto', 'valor_presente'}:
            out[col] = out[col].map(lambda x: f'{x:,.6f}'.replace(',', 'X').replace('.', ',').replace('X', '.'))
        elif col == 'prazo_anos':
            out[col] = out[col].map(lambda x: f'{x:.4f}'.replace('.',','))
        elif col == 'spot_aa':
            out[col] = out[col].map(lambda x: fmt_pct(x))
    return f"""
    {DASH_STYLE}
    <div class="rf-root">
        <div class="rf-section-title">Cashflows</div>
        <div class="rf-scroll-table">{out.to_html(index=False, escape=False)}</div>
    </div>
    """

def criar_dashboard_app():
    # Instanciação dos widgets
    csv_path_widget = widgets.Text(value=getattr(curva, 'curva_csv_path', 'CurvaZero_.csv'), description='CSV curva', layout=widgets.Layout(width='300px'))
    vf_widget = widgets.FloatText(value=1000, description='VF', step=100, layout=widgets.Layout(width='300px'))
    vencimento_widget = widgets.FloatSlider(value=4.0, min=0.5, max=10.0, step=0.5, description='Prazo', continuous_update=False, readout_format='.1f', layout=widgets.Layout(width='300px'))
    tem_cupom_widget = widgets.Checkbox(value=True, description='Título com cupom', layout=widgets.Layout(width='300px'))
    frequencia_widget = widgets.Dropdown(options=[1, 2, 4, 12], value=2, description='Freq.', layout=widgets.Layout(width='300px'))
    cupom_widget = widgets.FloatSlider(value=0.10, min=0.00, max=0.25, step=0.0025, description='Cupom', continuous_update=False, readout_format='.2%', layout=widgets.Layout(width='300px'))
    reload_button = widgets.Button(description='Recarregar curva', icon='refresh', layout=widgets.Layout(width='300px'))

    status_out = widgets.HTML()
    metricas_out = widgets.HTML()
    out_curva_spot = widgets.Output()
    out_fatores = widgets.Output()
    out_cashflows = widgets.Output()
    tabela_cf_out = widgets.HTML()

    def atualizar_estado_cupom(*args):
        frequencia_widget.disabled = not tem_cupom_widget.value
        cupom_widget.disabled = not tem_cupom_widget.value

    def atualizar_dashboard(*args):
        atualizar_estado_cupom()
        try:
            status_out.value = ''
            amostra = curva.read_ettj_pref_anbima(csv_path_widget.value)
            curva_ettj = curva.Curva(amostra)

            cupom_args = [cupom_widget.value, frequencia_widget.value] if tem_cupom_widget.value else []
            titulo = curva.TituloPref(vf_widget.value, vencimento_widget.value, *cupom_args)

            pv = titulo.pv(curva_ettj)
            ytm = titulo.ytm(pv)
            dur_fw = titulo.duration_fisher_weil(curva_ettj)
            dur_mac = titulo.duration_macaulay(pv)
            dur_mod = titulo.duration_modificada(pv)
            dv01 = titulo.dv01(pv)

            cfs = titulo.cashflows.copy()
            cfs['spot_aa'] = cfs['prazo_anos'].map(curva_ettj.spot)
            cfs['desconto'] = cfs['prazo_anos'].map(curva_ettj.fator_desconto)
            cfs['valor_presente'] = cfs['fluxo'] * cfs['desconto']
            metricas_out.value = metricas_html(pv, ytm, dur_fw, dur_mac, dur_mod, dv01)
            tabela_cf_out.value = tabela_html(cfs)

            amostra_plot = curva_ettj.amostra.copy()
            amostra_plot['prazo_anos'] = amostra_plot['VERTICES'] / curva.PERIODO_TAXA_ANUAL

            def draw_spot():
                fig = go.Figure()
                fig.add_scatter(x=amostra_plot['prazo_anos'], y=amostra_plot['ETTJ PREF'] * 100, mode='lines+markers', name='Spot')
                fig.update_layout(title='Curva Spot', xaxis_title='Prazo (anos)', yaxis_title='Taxa a.a. (%)', height=300, template='plotly_white')
                return fig

            def draw_fatores():
                fig = go.Figure()   
                fig.add_scatter(x=amostra_plot['prazo_anos'], y=amostra_plot['FATOR DESC'], mode='lines+markers', name='Fator')   
                fig.update_layout(title='Fatores de desconto', xaxis_title='Prazo (anos)', yaxis_title='Fator', height=300, template='plotly_white')   
                return fig

            def draw_cashflows():
                fig = go.Figure()
                fig.add_bar(x=cfs['prazo_anos'], y=cfs['fluxo'], name='Cashflow')
                fig.update_layout(title='Cashflows', xaxis_title='Prazo (anos)', yaxis_title='Fluxo', height=300, template='plotly_white')
                return fig

            fig_to_output(out_curva_spot, draw_spot)
            fig_to_output(out_fatores, draw_fatores)
            fig_to_output(out_cashflows, draw_cashflows)

        except Exception as e:
            status_out.value = f"<span style='color:#b00020'>Erro: {type(e).__name__}: {e}</span>"
            metricas_out.value = ''
            tabela_cf_out.value = ''
            for out in [out_curva_spot, out_fatores, out_cashflows]:
                with out:
                    clear_output(wait=True)

    for w in [csv_path_widget, vf_widget, vencimento_widget, tem_cupom_widget, frequencia_widget, cupom_widget]:
        w.observe(atualizar_dashboard, names='value')

    reload_button.on_click(atualizar_dashboard)

    # Montagem do Layout Final
    controles = widgets.VBox(
        [widgets.HTML('<h3 style="margin:0 0 8px 0">Controles</h3>'), csv_path_widget, reload_button,
         widgets.HTML('<hr style="width:100%; border:0; border-top:1px solid #e0e0e0">'),
         vf_widget, vencimento_widget, tem_cupom_widget, frequencia_widget, cupom_widget, status_out],
        layout=widgets.Layout(width='340px', min_width='340px', padding='12px', border='1px solid #d9e1e8', border_radius='10px')
    )

    metricas_out.layout = widgets.Layout(flex='1 1 auto', min_width='560px', padding='12px', border='1px solid #d9e1e8', border_radius='10px')

    painel_superior = widgets.HBox(
        [controles, metricas_out],
        layout=widgets.Layout(width='100%', display='flex', flex_flow='row nowrap', align_items='stretch', gap='16px', justify_content='center')
    )

    for out in [out_curva_spot, out_fatores, out_cashflows]:
        out.layout = widgets.Layout(width='33%', min_width='310px', border='1px solid #d9e1e8', border_radius='10px', padding='8px')

    graficos = widgets.HBox(
        [out_curva_spot, out_fatores, out_cashflows],
        layout=widgets.Layout(width='100%', display='flex', flex_flow='row nowrap', gap='12px', justify_content='space-between')
    )

    dashboard = widgets.VBox(
        [widgets.HTML('<h2 style="margin-bottom:4px">Dashboard Executivo de Renda Fixa</h2>'),
         widgets.HTML('<div style="color:#607d8b; margin-bottom:12px">Curva spot, fatores de desconto, métricas analíticas e cashflows do título.</div>'),
         painel_superior, graficos, tabela_cf_out],
        layout=widgets.Layout(width='100%', display='flex', flex_flow='column nowrap', gap='14px')
    )

    atualizar_dashboard()
    return dashboard
