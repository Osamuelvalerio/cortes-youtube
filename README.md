# Allcuts V3 • Cortes para YouTube

Gerador local de Shorts com revisão editorial em JSON. A seleção dos trechos e o texto da narração são definidos pelo editor ou pelo chat. Sem publicação automática e sem chave de API.

## Começar no Windows x64

1. Extraia a pasta completa em C:\Cortes\Allcuts_V3. São necessários Python 3.11 x64 com o lançador py e FFmpeg com libass e ffprobe no PATH. Se preciso, rode `winget install -e --id Python.Python.3.11` e `winget install -e --id Gyan.FFmpeg`. Reabra o terminal.
2. Dê dois cliques em TESTAR.bat. Na primeira vez, permita tempo para a instalação em .venv311 e o download de modelos. O GitHub usa uma amostra sintética com voz e fundo azul. O ZIP com amostra.mp4 usa o trecho do debate e as correções de exemplo.json.
3. Para produzir, abra INICIAR.bat. Cole a URL, um ID de vídeo ou o caminho completo do arquivo. Também pode arrastar um vídeo sobre o BAT. Use arquivos e vídeos que você possa processar. Se o serviço exigir login, use um MP4 local autorizado. Para o yt-dlp, se faltar o ambiente JavaScript, instale Deno com `winget install -e --id DenoLand.Deno` e reabra.
4. O programa verifica primeiro a pasta downloads ao lado da pasta do projeto. Exemplo C:\Cortes\downloads\MAkAGR2Omw4.mp4. Faz a transcrição em português e abre trabalhos\ID. Envie transcricao.txt ao chat e peça os cortes no formato do modelo.json, com narração e frases completas. Revise nomes e conclusões. O reconhecimento automático pode errar, sobretudo em falas simultâneas.
5. Com a janela aberta, coloque um JSON em trabalhos\ID\entrada. Use um único arquivo com vários cortes para produzir em lote. A primeira entrada válida dispara a execução. Se fechar antes, reabra o mesmo link. A transcrição fica em cache. Após o sucesso o plano é arquivado fora da entrada.
6. Cada resultado fica em trabalhos\ID\Nome_data_hora_sufixo\final.mp4, acompanhado do plano e das legendas. Revise o áudio, as emendas e o enquadramento antes de publicar. A próxima execução cria outra pasta.

## Plano

Exemplo com intervalos em segundos a partir do início do episódio. O campo video deve identificar a fonte usada. Use nomes simples sem espaços ou acentos.

```json
{"video":"MAkAGR2Omw4.mp4","cortes":[{"nome":"Filhos","trechos":[[1720.68,1735.4]],"narracao":"Quem cuida dos filhos quando a mãe está sobrecarregada?","cta":true,"marca":true,"progresso":true,"legendas_ativas":true,"rastreio":true,"nvenc":true}]}
```

Cada item pode concatenar vários pares [início,fim]. Inclua a duração da introdução na sua avaliação do limite de publicação. Narração vazia desliga a voz. A introdução usa o primeiro quadro escurecido. Use false nos interruptores que quiser desligar. cobrir_topo amplia a faixa da marca. O rastreador estima planos solo, dupla ou grupo em fontes horizontais 16:9 e mantém a composição de fontes verticais. Não identifica o falante pelo áudio. A GPU NVIDIA só é usada na codificação final quando detectada e compatível. Há alternativa por CPU.

Aceita também o objeto avulso da V2 com nome, video e trechos. Arraste o JSON sobre INICIAR.bat se a fonte já estiver em downloads. O campo legado T é ignorado. Para substituir a transcrição automática inteira use legendas com linhas [início,fim,"L","texto"] relativas à montagem sem introdução. Neste modo a duração das palavras é estimada dentro de cada linha. Veja exemplo.json. Sem linhas L, o programa usa os tempos reconhecidos pelo Whisper. Não edite o modelo na pasta entrada antes de terminar de gravar.

## Componentes e testes

Python, FFmpeg, yt-dlp, Faster Whisper base, Piper Faber pt_BR, OpenCV e BlazeFace do MediaPipe. Arte em ASS. Modelos baixados de [Systran](https://huggingface.co/Systran/faster-whisper-base) e [Piper](https://huggingface.co/rhasspy/piper-voices/tree/main/pt/pt_BR/faber/medium), verificados por SHA-256. Cada componente mantém sua licença. Os arquivos locais ficam fora do Git. Para validar a espera e o mapeamento temporal, execute `py -3.11 verificar.py` sem precisar de vídeo.
