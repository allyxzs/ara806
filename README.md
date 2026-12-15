# ARA 806 — Animação

![Demonstração do ARA 806: o zoótropo girando, a bola quicando e o palito andando](assets/demo.gif)

<img src="assets/logo.svg" width="96" align="left" alt="Logo do ARA 806: um zoótropo de madeira com fendas e uma bola vermelha">

**O desenho anda quadro a quadro.**

Ferramenta local de animação 2D: você define **keyframes** (posição,
rotação, escala e opacidade ao longo do tempo) e o ARA 806 interpola o
resto com **easing** de verdade — linear, ease-in, ease-out, ease-in-out,
**bounce** (a bola que quica) e **elastic** (o que passa do ponto e
oscila). Amostra a cena em qualquer fps (os clássicos **12 e 24** do
desenho animado), monta a **folha de exposição** (timing chart), mostra o
**papel-cebola** (onion skin) dos quadros vizinhos, gera um **ciclo de
caminhada procedural** de personagem-palito e exporta **SVG animado
(SMIL)** e **CSS @keyframes** prontos para usar.

> **Sem IA, sem nuvem.** É matemática de keyframes rodando na sua máquina:
> nenhum dado sai do computador, não há conta nem telemetria. A interface
> web é um **zoótropo** — tambor de madeira com fendas e tira de quadros —
> servido só em `127.0.0.1:8060`.

![Print do zoótropo do ARA 806 com a bola, o palito e a tira de quadros](assets/print.png)

## O que ele faz

- **Keyframes por trilha**: cada objeto tem sua trilha; o easing declarado
  num keyframe vale para o trecho até o próximo. Propriedade omitida num
  keyframe é herdada do anterior (só declare o que muda).
- **Amostragem em fps**: transforma a cena contínua em quadros numerados,
  com tempo e propriedades de cada objeto.
- **Folha de exposição**: grade quadro × trilha com ● (keyframe),
  ○ (interpolado) e — (hold, parado) — a folha que o animador preenche
  antes de desenhar.
- **Onion skin**: os quadros antes/depois de um quadro, com opacidade de
  fantasma, para desenhar o movimento enxergando os vizinhos.
- **Ciclo de caminhada**: articulações do palito (cabeça, ombros,
  cotovelos, mãos, quadril, joelhos e pés) para qualquer fase 0–1, com
  pernas e braços em oposição e as fases contato/descida/passagem/subida.
- **Exportação**: SVG animado com SMIL (`<animate>` por propriedade,
  valores amostrados a 24 fps) e CSS `@keyframes` direto dos keyframes.

## Exemplos reais (demo offline, valores conferidos)

`./bin/ara806 demo` roda a cena fixa **“A bola e a estrela”** (2,0 s,
trilhas `bola` e `estrela`), sem rede e sem relógio:

```text
ARA 806 · Animação — demo: A bola e a estrela (2.0 s, trilhas: bola, estrela)
Quadros: 25 a 12 fps · 49 a 24 fps
Easing no meio do caminho (u=0,5): linear 0.5000 · ease-in 0.2500 · ease-out 0.7500 · ease-in-out 0.5000 · bounce 0.7656 · elastic 1.0156
  bola t=0.0s x=40.00 y=40.00 rotação=0°
  bola t=0.5s x=162.50 y=154.84 rotação=138°
  bola t=1.0s x=200.00 y=190.00 rotação=180°
  bola t=1.5s x=280.00 y=190.00 rotação=270°
  bola t=2.0s x=360.00 y=190.00 rotação=360°
Folha de exposição: 25 linhas (12 fps) · onion skin do quadro 13: 5 quadros
  caminhada fase 0.25 (descida): pé direito [76.0, 132.0] · pé esquerdo [24.0, 132.0]
Exportação: SVG animado 8617 bytes · CSS 975 bytes
```

Repare no **bounce**: na metade do tempo a bola já percorreu 76,56% do
caminho (x=162,50 de 40→200) — ela cai rápido e quica até assentar. O
**elastic** passa de 1 (1,0156): é o overshoot que faz a estrela “estourar”
antes de acomodar.

![Gráfico gerado pelo próprio código: curvas de easing e trajetória da bola](assets/grafico.svg)

## Como rodar

Só Python 3.10+ da biblioteca padrão — nenhuma dependência.

```bash
./bin/ara806 demo                          # cena fixa, valores conferidos
./bin/ara806 amostrar --fps 24             # 49 quadros da cena da demo
./bin/ara806 amostrar --arquivo exemplo/cena.json --fps 12
./bin/ara806 folha --fps 12                # folha de exposição (● ○ —)
./bin/ara806 caminhada --fase 0.25         # articulações do palito
./bin/ara806 exportar-svg --saida cena.svg # SVG animado (SMIL)
./bin/ara806 exportar-css                  # CSS @keyframes
./bin/ara806 grafico                       # regenera assets/grafico.svg
./bin/ara806 serve                         # zoótropo em 127.0.0.1:8060
./bin/ara806 --version
```

Uma cena é JSON simples (veja `exemplo/cena.json`):

```json
{"nome": "minha cena", "duracao": 2.0, "largura": 400, "altura": 240,
 "trilhas": [{"nome": "bola", "keyframes": [
   {"t": 0.0, "x": 40, "y": 40, "easing": "bounce"},
   {"t": 1.0, "x": 200, "y": 190, "rotacao": 180}]}]}
```

## Interface web — o zoótropo

`./bin/ara806 serve` abre em `http://127.0.0.1:8060` um tambor de madeira
com fendas: aperte **girar o tambor** e a bola quica enquanto o palito
anda; ajuste o **fps** (2–24), troque o **easing** da bola e veja a tira
de quadros mudar, ligue/desligue o **papel-cebola**. A placa na base
mostra os números reais da demo vindos da API local.

## API JSON (só localhost)

| Rota | O que devolve |
|---|---|
| `GET /api/health` | `{"ok": true, "agente": "ARA 806 Animação"}` |
| `GET /api/demo` | resumo da demo (quadros, easing, amostras, caminhada) |
| `GET /api/amostrar?fps=24` | quadros da cena da demo |
| `POST /api/amostrar` | `{"cena": {...}, "fps": 12}` → quadros + folha |
| `GET /api/folha?fps=12` | folha de exposição da demo |
| `GET /api/caminhada?fase=0.25` | articulações do palito na fase |
| `GET /api/exportar-svg` | SVG animado (SMIL) da demo |
| `GET /api/exportar-css` | CSS @keyframes da demo |

## Testes

```bash
make test    # 21 testes: easing, interpolação, folha, onion skin,
             # caminhada, exportação, demo, CLI e servidor
make check   # testes + gráfico regenerado idêntico byte a byte
make assets  # regenera print.png e demo.gif (PIL)
```

## Privacidade

Tudo local: o servidor escuta apenas em `127.0.0.1`, a demo e os testes
são 100% offline e nenhuma cena sai da sua máquina.

## Licença

MIT © 2026 allyxzs — veja [LICENSE](LICENSE).
