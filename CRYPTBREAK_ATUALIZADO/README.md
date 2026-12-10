# CRYPTBREAK — Operação Código Fantasma

Jogo educativo de criptografia desenvolvido em Python com Tkinter.

## Requisitos
- Python 3.10 ou superior
- Tkinter (normalmente incluído na instalação do Python para Windows)
- Biblioteca `cryptography` para habilitar as demonstrações AES/Fernet e RSA

## Instalação no Windows (PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

Se o PowerShell bloquear a ativação do ambiente virtual, execute apenas nesta janela:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## Como jogar
1. Inicie a investigação.
2. Resolva as cinco missões em sequência.
3. Use dicas quando necessário; elas reduzem a pontuação daquela missão.
4. O progresso é salvo automaticamente em `cryptbreak_save.json`, na mesma pasta de `main.py`.

## Conteúdo didático
1. Cifra de César.
2. Cifra de Vigenère.
3. Representação binária e hexadecimal.
4. Criptografia simétrica AES/Fernet e assimétrica RSA.
5. Integridade com hash SHA-256.

As cifras clássicas são apresentadas para fins educacionais e não devem ser usadas para proteger dados reais.
