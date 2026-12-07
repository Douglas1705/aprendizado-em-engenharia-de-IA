# Engenharia de LLMs: Entendendo Tokens, Raciocínio e Custos Ocultos

## Objetivo
> Documentar de forma prática como os Grandes Modelos de Linguagem (LLMs) processam e cobram **tokens**, explorando a diferença entre o dimensionamento de treinamento e de inferência (*Training vs. Inference-Time Scaling*), o funcionamento dos tokens de raciocínio ocultos e os principais "custos invisíveis" na engenharia de IA em produção.

---

## Sumário
1. [O que são Tokens?](#1-o-que-são-tokens)
2. [Training-Time vs. Inference-Time Scaling](#2-training-time-vs-inference-time-scaling)
3. [Tokens de Raciocínio Ocultos (`reasoning_effort`)](#3-tokens-de-raciocínio-ocultos-reasoning_effort)
4. [Exemplo Prático em Python](#4-exemplo-prático-em-python)
5. [Os Outros "Custos Invisíveis" na Engenharia de LLM](#5-os-outros-custos-invisíveis-na-engenharia-de-llm)
6. [Conclusão](#6-conclusão)

---

## 1. O que são Tokens?
Tokens são as unidades básicas de texto que um LLM lê e gera. Eles não correspondem exatamente a palavras inteiras — podem ser palavras curtas, pedaços de palavras (sílabas ou prefixos), espaços ou sinais de pontuação.

* **Regra prática:** Em inglês, 1.000 tokens equivalem a cerca de 750 palavras. Em português, devido à acentuação e morfologia, a proporção costuma ser um pouco maior (cerca de 1,3 a 1,5 tokens por palavra).
* **Modelo de cobrança:** As APIs de LLM cobram por uso com base em duas métricas principais:
  * **Tokens de Entrada (*Input/Prompt Tokens*):** Tudo o que você envia para o modelo ler.
  * **Tokens de Saída (*Output/Completion Tokens*):** Tudo o que o modelo gera como resposta (geralmente de 3x a 5x mais caros que os tokens de entrada).

---

## 2. Training-Time vs. Inference-Time Scaling
Para tornar uma IA mais capaz, existem duas abordagens principais de investimento computacional:

| Dimensão | Tempo de Treinamento (*Training-Time*) | Tempo de Inferência (*Inference-Time*) |
| :--- | :--- | :--- |
| **Analogia** | Estudar anos antes da prova. | Rascunhar cálculos durante a prova. |
| **Como funciona** | Modelos maiores (mais parâmetros) e mais dados de treino. | O modelo gasta mais tempo "pensando" antes de responder. |
| **Tipo de resposta** | Rápida, direta e intuitiva. | Analítica, lógica e verificada passo a passo. |
| **Quando ocorre o custo** | Uma única vez, antes do lançamento do modelo. | A cada requisição feita pelo usuário na API. |

---

## 3. Tokens de Raciocínio Ocultos (`reasoning_effort`)
Em modelos com capacidade de raciocínio (como as séries `o1/o3`, `DeepSeek-R1` ou modelos híbridos modernos), é possível controlar o esforço de pensamento no momento da inferência através de parâmetros como `reasoning_effort` (`none`, `low`, `medium`, `high`).

* **Com `reasoning_effort="none"`:** Nenhum rascunho interno é criado. O modelo responde imediatamente usando apenas seu conhecimento prévio. Você paga apenas pelos tokens visíveis.
* **Com `reasoning_effort` ativo (`low` a `high`):** Antes de responder, o modelo gera um **bloco de notas invisível** para testar hipóteses, validar regras lógicas e corrigir erros.

> ⚠️ **Atenção ao Faturamento:** Embora os tokens de raciocínio sejam ocultos na resposta final da API, **eles são cobrados integralmente como tokens de saída (*output*)**. Uma resposta visível de apenas 3 tokens pode ter custado 400 tokens de raciocínio nos bastidores.

---

## 4. Exemplo Prático em Python
Abaixo, um exemplo de como testar o impacto do raciocínio em uma pegadinha clássica de probabilidade e como auditar o gasto de tokens ocultos usando o objeto `usage` da API:

```python
import openai

# Problema lógico: A resposta intuitiva errada é 50%. A correta é 66,7% (2/3).
prompt = [
    {
        "role": "user",
        "content": "You toss 2 coins. One of them is heads. What's the probability the other is tails? Answer with the probability only."
    }
]

# Chamada ativando o dimensionamento no tempo de inferência
response = openai.chat.completions.create(
    model="gpt-6-luna",
    messages=prompt,
    reasoning_effort="low"
)

# Exibindo a resposta final visível
print("Resposta:", response.choices[0].message.content)

# Auditando os tokens gastos (visíveis + ocultos)
total_saida = response.usage.completion_tokens
tokens_ocultos = response.usage.completion_tokens_details.reasoning_tokens
tokens_visiveis = total_saida - tokens_ocultos

print(f"Tokens Visíveis: {tokens_visiveis}")
print(f"Tokens de Raciocínio Ocultos (Cobrados): {tokens_ocultos}")
print(f"Total Faturado na Saída: {total_saida}")
```

### Armadilha do `max_completion_tokens`
O parâmetro `max_completion_tokens` limita a **soma** dos tokens ocultos com os visíveis. Se você definir um limite muito baixo (ex: `50` tokens) com `reasoning_effort="high"`, o modelo pode gastar todo o orçamento pensando e retornar uma resposta vazia — gerando cobrança sem entrega de valor.

---

## 5. Os Outros "Custos Invisíveis" na Engenharia de LLM
Além do raciocínio oculto, colocar aplicações de IA em produção exige atenção a três fatores que multiplicam o consumo de tokens:

1. **Efeito Bola de Neve em Chats (*Multi-turn*):** APIs de LLM são *stateless* (sem memória). A cada nova interação, a aplicação precisa reenviar todo o histórico da conversa como tokens de entrada. Na 20ª mensagem, você paga para o modelo reler as 19 anteriores.
2. **System Prompts Extensos:** Instruções de sistema, regras de negócio e exemplos (*few-shot*) são enviados em 100% das chamadas. *Nota: Os tokens de raciocínio ocultos de rodadas anteriores não são reenviados no histórico.*
3. **Agentes e *Tool Calling*:** Quando um modelo consulta bancos de dados ou APIs externas, ele realiza múltiplas chamadas internas antes de responder ao usuário, multiplicando o consumo por requisição.

---

## 6. Conclusão
Ser um Engenheiro de LLM vai muito além de escrever bons prompts: envolve dominar a arquitetura de custos (*LLMOps / FinOps*). 

Em ambientes de produção, o sucesso de uma aplicação depende do equilíbrio constante entre três pilares:
* **Qualidade e Precisão** (usar raciocínio onde a lógica exige);
* **Latência** (manter a resposta rápida para o usuário);
* **Eficiência Financeira** (rotear tarefas simples para `reasoning_effort="none"`, aplicar *Prompt Caching* e monitorar tokens visíveis e invisíveis).
