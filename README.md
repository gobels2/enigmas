# Enigmas

Um livro de atividades para imprimir: capa e 15 páginas de labirintos, sudokus, códigos e lógica, para crianças de cerca de 7 anos. O gabarito vem em um segundo PDF.

English: [README.en.md](README.en.md)

![A capa do livro, com dois gatos e um labirinto redondo, e o labirinto do foguete no gabarito, com o caminho em vermelho](assets/cover.png)

Baixe o PDF e imprima. A criança vai:

1. **Achar o caminho.** Cinco páginas são de labirintos: de quatro entradas, de anéis, de colmeia e em forma de foguete.
2. **Pensar antes de escrever.** Sete páginas são de lógica: sudokus, pistas, balanças, contas secretas, padrões, setas, cubos e coordenadas.
3. **Olhar com atenção.** Três páginas misturam fios embolados, 12 diferenças e uma mensagem em código.

Folha A4. De graça para casa e para a sala de aula. Sem conta, sem cadastro.

| | | | |
|---|---|---|---|
| ![Capa do livro Enigmas, com dois gatos e um labirinto redondo](previews/00-capa.png) | ![Página 4: pistas, balanças e uma corrida](previews/04.png) | ![Página 8: labirinto em forma de foguete](previews/08.png) | ![Página 12: dois gatos iguais e o jogo dos 12 erros](previews/12.png) |

## Por que isso existe

Eu queria um livro de atividades em português com mais lógica, para imprimir em casa. Fiz este com código, para poder conferir cada labirinto e cada resposta. É para mães, pais e professores.

## O que você precisa

- Uma impressora e papel A4
- Um leitor de PDF, como o próprio navegador

## Instalação

Não há nada para instalar. Baixe o PDF e imprima:

- [Baixar o livro](https://github.com/gobels2/enigmas/raw/main/pdf/enigmas.pdf) (capa e 15 páginas)
- [Baixar o gabarito](https://github.com/gobels2/enigmas/raw/main/pdf/enigmas-gabarito.pdf) (as mesmas 15 páginas, com as respostas em vermelho)

O código é MIT. As pinturas e os PDFs têm regra própria, em [ART.md](ART.md): de graça para casa e escola, sem venda.

Na janela de impressão, escolha papel A4. Se a impressora cortar a borda, escolha "Ajustar à página".

## Como usar

Cada página tem, no alto, um recado "Para o adulto": o que a página trabalha e uma dica. As páginas não dependem uma da outra. Dá para imprimir só as que você quer.

| Página | O que tem |
|---|---|
| 1. Sudoku | Dois sudokus de 4 com figuras e um de 6 com números |
| 2. Quatro entradas | Um labirinto com quatro entradas e um de sete anéis |
| 3. Fios embolados | Seguir sete fios e pintar outros seis |
| 4. Detetive | Quem mora em cada casa, balanças e uma corrida, tudo por pistas |
| 5. Na ordem certa | Um labirinto com cinco paradas e uma colmeia |
| 6. Contas secretas | Frutas que valem números, pirâmides e máquinas de números |
| 7. Padrões | Linhas de números, quadros com uma peça que falta e sequências |
| 8. O foguete | Um labirinto em forma de foguete e um labirinto comprido |
| 9. Programador | Códigos com números e setas |
| 10. Blocos e formas | Contar cubos, girar peças e contar quadrados |
| 11. Labirinto gigante | Nove anéis e quatro bichos, e um labirinto com três entradas |
| 12. Olho vivo | Dois gatos iguais e 12 diferenças |
| 13. Coordenadas | Letra e número, e um desenho escondido |
| 14. O grande labirinto | Quatro saídas e peixes para contar |
| 15. Desafio final | Contar de 3 em 3, uma mensagem secreta e um desenho para colorir |

### Quer mudar o livro?

Esta parte é para quem quer o nome da criança na capa, ou quer mexer no código. Você precisa de:

- [Python](https://www.python.org/downloads/) 3.12 ou mais novo
- [Git](https://git-scm.com/downloads)
- [Google Chrome](https://www.google.com/chrome/)

No Windows, se o instalador do Python mostrar a opção "Add python.exe to PATH", marque essa opção. Sem ela, o PowerShell não encontra o comando `python`.

```
git clone https://github.com/gobels2/enigmas
cd enigmas
python -m pip install -r requirements.txt
```

Deu certo quando aparece uma linha que começa com `Successfully installed` ou `Requirement already satisfied`.

```
python src/build_enigmas.py --nome "Ana"
```

Leva alguns minutos. Os dois arquivos ficam na pasta `meu-livro`, dentro da pasta `enigmas`: `enigmas.pdf` e `enigmas-gabarito.pdf`. A capa diz "Livro da Ana". Sem `--nome`, a capa tem uma linha para escrever o nome à mão. Quando o primeiro nome termina em "a", a capa usa "da". Nos outros casos, usa "de". Para escolher, use `--artigo do`, `--artigo da` ou `--artigo de`.

### Nunca usou um terminal?

**Windows**

1. Aperte a tecla Windows, digite `powershell` e aperte Enter.
2. Copie o primeiro bloco acima, clique com o botão direito na janela para colar e aperte Enter.
3. Espere aparecer uma nova linha vazia. Compare o texto com a frase abaixo do bloco.
4. Na mesma janela, cole o segundo bloco, troque `Ana` pelo nome que você quer e aperte Enter.
5. Quando aparecer `Pronto` pela segunda vez, digite `explorer meu-livro` e aperte Enter. A pasta com os dois PDFs abre. Ela fica em `%USERPROFILE%\enigmas\meu-livro`.

**macOS**

1. Aperte Command e Espaço, digite `terminal` e aperte Enter.
2. Copie o primeiro bloco acima, aperte Command e V para colar e aperte Enter.
3. Espere aparecer uma nova linha vazia. Compare o texto com a frase abaixo do bloco.
4. Na mesma janela, cole o segundo bloco, troque `Ana` pelo nome que você quer e aperte Enter.
5. Quando aparecer `Pronto` pela segunda vez, digite `open meu-livro` e aperte Enter. A pasta com os dois PDFs abre. Ela fica em `~/enigmas/meu-livro`.

No macOS, escreva `python3` no lugar de `python`.

## O que ele não faz

- Não inventa um livro novo a cada vez. As páginas são sempre as mesmas, e só a capa muda.
- Não tem níveis. As 15 páginas foram feitas para cerca de 7 anos.
- Nem toda atividade tem uma resposta só. Na página 9, a parte 3 tem dois códigos certos, e o gabarito mostra os dois.
- Os textos do livro estão só em português.
- Testei os comandos só no Windows.

## Como funciona

Cada labirinto e cada sudoku nasce de um número fixo (uma semente), então o livro sai igual toda vez. Sudokus, pistas, contas de frutas, pirâmides e peças giradas só entram no livro quando o código encontra uma única resposta. Nos sudokus e nas pirâmides, ninguém precisa chutar. O gabarito usa os mesmos dados da página.

Depois, `python src/check_enigmas.py` confere os labirintos na página já desenhada: a linha da resposta não pode cruzar uma parede, e só a porta certa pode levar ao fim. Os testes rodam com `python -m unittest discover tests`.

## Créditos e licença

O código é MIT. Veja [LICENSE](LICENSE).

As pinturas foram feitas por IA, com o Google Gemini. Você pode imprimir e compartilhar o livro de graça, em casa e na sala de aula. Não pode vender. Veja [ART.md](ART.md).

- [Fredoka](https://github.com/hafontia/Fredoka-One), [Nunito](https://github.com/googlefonts/nunito) e [Playwrite](https://github.com/TypeTogether/Playwrite): as letras do livro, SIL Open Font License 1.1
- [Playwright](https://github.com/microsoft/playwright-python) (Apache 2.0), [pypdf](https://github.com/py-pdf/pypdf) (BSD), [Pillow](https://github.com/python-pillow/Pillow) (MIT-CMU) e [NumPy](https://github.com/numpy/numpy) (BSD): usados pelo código, não incluídos aqui

O nome Ohna, a marca e a arte da capa não fazem parte da licença MIT.

Feito por [Leo Göbel](https://github.com/gobels2) com Claude Code · [ohna.net](https://ohna.net)
