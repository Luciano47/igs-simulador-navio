# 🚢 IGS — Simulador de Gás Inerte (Navio Petroleiro)

Simulador didático do Sistema de Gás Inerte (IGS) de um navio petroleiro, em Python com Tkinter. Para estudos e testes em bancada virtual — **não** é um sistema de controle para instalação naval real.

## Como rodar

```bash
python3 igs_simulador_navio.py
```

Precisa de ambiente com tela (usa Tkinter, nativo do Python).

## O que ele tem

- **Visão Geral:** O₂, pressão, vazão e volume do gás inerte, temperaturas, nível e pH da água, com painel de alarmes
- **P&ID / Planta:** desenho do processo — queimador → torre de lavagem (scrubber) → ventilador → tanques de carga
- **Testes de Bancada:** ligar/desligar queimador, ventilador e bomba; simular falhas (sensor de temperatura, sensor de pressão, baixo nível de água, O₂ alto, trip do ventilador); ajustar a carga de combustível
- **Histórico:** gráfico de tendências (O₂, pressão, nível), registro de eventos e exportação para CSV

## Correções nesta versão

- **Reiniciar** agora limpa também o histórico/gráfico e zera o relógio da simulação (antes os dados antigos continuavam no gráfico)
- Os **eventos registrados** (iniciar, parar, falhas) eram gravados mas não apareciam em lugar nenhum — agora são exibidos na aba Histórico
- Fechar a janela encerra o ciclo de atualização corretamente
- Correção frágil na legenda do gráfico de tendências, que podia se confundir com séries de valores iguais

## Estrutura

- `igs_simulador_navio.py` — programa completo (classe `IGSSimulator`)
