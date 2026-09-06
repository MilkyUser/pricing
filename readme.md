# Estudo de Precificação - Renda Fixa

## Objetivo

Uma exploração prática sobre a modelagem de curvas de juros (ETTJ) e a precificação de títulos pré-fixados brasileiros (com e sem cupons).

- Foco: Aprendizado prático e consolidação de conceitos quant/financeiros.
- Premissa: Entender a lógica por trás dos preços, fatores de desconto, *durations* (Fisher-Weil, Macaulay, Modificada) e sensibilidades (DV01) construindo os algoritmos "na unha".
- Google Colab: [Link para executar o notebook online] link.

## Uso

Instruções de instalação e ambiente no caso execução local:

Necessário um interpretador python.

```
git clone https://github.com/MilkyUser/pricing.git
cd pricing

python -m venv venv
source venv/bin/activate  # Linux/macOS

pip install -r requirements.txt

jupyter notebook
```

- Incluir uso/distribuição do módulo curva.py

## FAQ/Disclaimers

- Você usou IA??
    Óbvio. Mas como copiloto:
    - `curva.py`: mais ou menos 10%, apenas algumas dicas de síntaxe. As fórmulas são a materialização em código da matemática financeira.
    - `dashboard.ipynb`: 25%. Um pouco mais de liberdade no storytelling.
    - `ui.py`: 90%. A prioridade aqui não é estudo de UI. É dominar os instrumentos de mercado.

- A mas você "reinventa a roda"?
    Sim! Não vou competir com QuantLib TM (agora), o objetivo aqui é aprender a modelar o
    instrumentos de mercado "na unha" pra ter a bola no pé.
