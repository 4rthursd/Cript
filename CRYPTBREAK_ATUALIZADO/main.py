"""CRYPTBREAK: Operação Código Fantasma
Jogo educativo de criptografia em Python/Tkinter.
Execute: python main.py
"""

import base64
import hashlib
import json
import tkinter as tk
from tkinter import messagebox, ttk
from pathlib import Path

try:
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives.asymmetric import rsa, padding as rsa_padding
    from cryptography.hazmat.primitives import hashes
    CRYPTO_AVAILABLE = True
except ImportError:
    CRYPTO_AVAILABLE = False

# --------------------------- ALGORITMOS ---------------------------------

def caesar_encrypt(text, shift):
    result = []
    for char in text:
        if char.isascii() and char.isalpha():
            start = ord('A') if char.isupper() else ord('a')
            result.append(chr((ord(char) - start + shift) % 26 + start))
        else:
            result.append(char)
    return ''.join(result)


def caesar_decrypt(text, shift):
    return caesar_encrypt(text, -shift)


def vigenere_transform(text, key, decrypt=False):
    key = ''.join(c.upper() for c in key if c.isascii() and c.isalpha())
    if not key:
        raise ValueError('A chave precisa conter pelo menos uma letra de A a Z.')
    result, index = [], 0
    for char in text:
        if char.isascii() and char.isalpha():
            start = ord('A') if char.isupper() else ord('a')
            shift = ord(key[index % len(key)]) - ord('A')
            if decrypt:
                shift = -shift
            result.append(chr((ord(char) - start + shift) % 26 + start))
            index += 1
        else:
            result.append(char)
    return ''.join(result)


def to_binary(text):
    return ' '.join(format(byte, '08b') for byte in text.encode('utf-8'))


def from_binary(value):
    bits = ''.join(value.split())
    if not bits or any(bit not in '01' for bit in bits) or len(bits) % 8:
        raise ValueError('Sequência binária inválida. Use grupos de 8 bits.')
    return bytes(int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)).decode('utf-8')


def to_hex(text):
    return text.encode('utf-8').hex(' ').upper()


def from_hex(value):
    try:
        return bytes.fromhex(value).decode('utf-8')
    except (ValueError, UnicodeDecodeError):
        raise ValueError('Sequência hexadecimal inválida.')


def sha256_text(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


# --------------------------- CONFIGURAÇÃO -------------------------------
BG = '#0b1020'
PANEL = '#141d32'
PANEL2 = '#1b2942'
GREEN = '#5df2a5'
CYAN = '#55c7ff'
WHITE = '#eaf2ff'
MUTED = '#9aabc4'
RED = '#ff7272'
YELLOW = '#ffd166'
DARK = '#07111c'
MISSION_NAMES = [
    ('A mensagem interceptada', 'Cifra de César'),
    ('A chave perdida', 'Cifra de Vigenère'),
    ('Arquivo corrompido', 'Binário e hexadecimal'),
    ('Comunicação segura', 'AES e RSA'),
    ('A prova definitiva', 'Hash SHA-256'),
]


class CryptbreakApp:
    def __init__(self, root):
        self.root = root
        self.root.title('CRYPTBREAK | Operação Código Fantasma')
        self.root.geometry('1080x760')
        self.root.minsize(760, 560)
        self.root.configure(bg=BG)
        self.root.protocol('WM_DELETE_WINDOW', self.on_close)

        self.save_path = Path(__file__).with_name('cryptbreak_save.json')
        self.score = 0
        self.completed = set()
        self.hints_used = set()
        self.current_frame = None
        self.animation_job = None
        self.pulse_state = False
        self.load_progress()

        self.style = ttk.Style()
        try:
            self.style.theme_use('clam')
        except tk.TclError:
            pass
        self.style.configure('CRYPT.Horizontal.TProgressbar', troughcolor=PANEL2,
                             background=GREEN, bordercolor=PANEL2,
                             lightcolor=GREEN, darkcolor=GREEN)
        self.show_home()
        self.animate_status()

    # --------------------------- PROGRESSO --------------------------------
    def load_progress(self):
        if not self.save_path.exists():
            return
        try:
            data = json.loads(self.save_path.read_text(encoding='utf-8'))
            self.score = max(0, int(data.get('score', 0)))
            self.completed = {int(n) for n in data.get('completed', []) if 0 <= int(n) <= 4}
            self.hints_used = {int(n) for n in data.get('hints_used', []) if 0 <= int(n) <= 4}
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            messagebox.showwarning('Save danificado', 'Não foi possível ler o progresso salvo. Um novo progresso será iniciado.')
            self.score, self.completed, self.hints_used = 0, set(), set()

    def save_progress(self):
        data = {
            'score': self.score,
            'completed': sorted(self.completed),
            'hints_used': sorted(self.hints_used),
        }
        try:
            self.save_path.write_text(json.dumps(data, indent=2), encoding='utf-8')
        except OSError as exc:
            messagebox.showerror('Erro ao salvar', f'Não foi possível salvar o progresso.\n{exc}')

    def on_close(self):
        if self.animation_job:
            self.root.after_cancel(self.animation_job)
        self.save_progress()
        self.root.destroy()

    def reset_progress(self):
        if messagebox.askyesno('Reiniciar investigação', 'Tem certeza de que deseja apagar a pontuação e todas as missões concluídas?'):
            self.score = 0
            self.completed.clear()
            self.hints_used.clear()
            self.save_progress()
            self.show_home()

    # --------------------------- INTERFACE --------------------------------
    def animate_status(self):
        """Pequena animação de atividade; after mantém o loop do Tkinter responsivo."""
        self.pulse_state = not self.pulse_state
        if hasattr(self, 'status_dot') and self.status_dot.winfo_exists():
            self.status_dot.configure(fg=GREEN if self.pulse_state else CYAN)
        self.animation_job = self.root.after(650, self.animate_status)

    def clear(self):
        if self.current_frame is not None:
            self.current_frame.destroy()
        # Área rolável: telas menores não escondem botões ou conteúdo.
        outer = tk.Frame(self.root, bg=BG)
        outer.pack(fill='both', expand=True)
        canvas = tk.Canvas(outer, bg=BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(outer, orient='vertical', command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side='right', fill='y')
        canvas.pack(side='left', fill='both', expand=True)
        frame = tk.Frame(canvas, bg=BG)
        window_id = canvas.create_window((0, 0), window=frame, anchor='nw')
        frame.bind('<Configure>', lambda _e: canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind('<Configure>', lambda e: canvas.itemconfigure(window_id, width=e.width))
        # Rolagem pelo scroll do mouse (Windows e Linux).
        canvas.bind_all('<MouseWheel>', lambda e: canvas.yview_scroll(int(-e.delta / 120), 'units'))
        canvas.bind_all('<Button-4>', lambda _e: canvas.yview_scroll(-1, 'units'))
        canvas.bind_all('<Button-5>', lambda _e: canvas.yview_scroll(1, 'units'))
        self.current_frame = outer
        self.content_frame = frame
        return frame

    def header(self, parent, eyebrow='CENTRO DE OPERAÇÕES'):
        top = tk.Frame(parent, bg=BG)
        top.pack(fill='x', padx=34, pady=(22, 10))
        tk.Label(top, text='CRYPTBREAK', bg=BG, fg=GREEN,
                 font=('Consolas', 25, 'bold')).pack(side='left')
        tk.Label(top, text='  /  OPERAÇÃO CÓDIGO FANTASMA', bg=BG, fg=MUTED,
                 font=('Consolas', 10, 'bold')).pack(side='left', pady=(9, 0))
        self.status_dot = tk.Label(top, text='● ONLINE', bg=BG, fg=GREEN,
                                   font=('Consolas', 9, 'bold'))
        self.status_dot.pack(side='right', pady=(9, 0))
        tk.Label(parent, text=eyebrow, bg=BG, fg=CYAN,
                 font=('Consolas', 9, 'bold')).pack(anchor='w', padx=36)

    def panel(self, parent, padx=34, pady=10):
        frame = tk.Frame(parent, bg=PANEL, highlightbackground='#263754', highlightthickness=1)
        frame.pack(fill='x', padx=padx, pady=pady)
        return frame

    def label(self, parent, text, size=11, color=WHITE, bold=False, **kwargs):
        return tk.Label(parent, text=text, bg=kwargs.pop('bg', PANEL), fg=color,
                        font=('Segoe UI', size, 'bold' if bold else 'normal'),
                        justify='left', wraplength=kwargs.pop('wraplength', 900), **kwargs)

    def button(self, parent, text, command, primary=False, state='normal'):
        btn = tk.Button(parent, text=text, command=command,
                        bg=GREEN if primary else PANEL2,
                        fg=DARK if primary else WHITE,
                        activebackground=CYAN, activeforeground=DARK,
                        disabledforeground='#60718b', font=('Segoe UI', 10, 'bold'),
                        relief='flat', bd=0, padx=16, pady=10,
                        cursor='hand2', state=state)
        btn.bind('<Enter>', lambda _e: btn.configure(bg=CYAN if state == 'normal' else PANEL2))
        btn.bind('<Leave>', lambda _e: btn.configure(bg=GREEN if primary else PANEL2))
        return btn

    def footer(self, parent):
        tk.Label(parent, text='CRYPTBREAK • JOGO EDUCATIVO DE CRIPTOGRAFIA • VERSÃO 2.0',
                 bg=BG, fg='#64748b', font=('Consolas', 8)).pack(pady=12)

    def add_entry(self, parent, label_text, default='', width=70):
        tk.Label(parent, text=label_text, bg=PANEL, fg=CYAN,
                 font=('Segoe UI', 10, 'bold')).pack(anchor='w', padx=25, pady=(8, 3))
        entry = tk.Entry(parent, width=width, bg='#0a1324', fg=WHITE,
                         insertbackground=WHITE, relief='flat', font=('Consolas', 11))
        entry.pack(anchor='w', padx=25, ipady=8, fill='x')
        if default:
            entry.insert(0, default)
        entry.bind('<Return>', lambda _e: None)
        return entry

    def feedback(self, parent, text, good=False):
        if hasattr(self, 'feedback_label') and self.feedback_label.winfo_exists():
            self.feedback_label.destroy()
        self.feedback_label = tk.Label(parent, text=text, bg=PANEL,
                                       fg=GREEN if good else RED,
                                       font=('Segoe UI', 10, 'bold'), wraplength=900,
                                       justify='left')
        self.feedback_label.pack(anchor='w', padx=25, pady=10)

    def hint(self, mission, text, parent):
        self.hints_used.add(mission)
        self.save_progress()
        self.feedback(parent, 'DICA: ' + text + ' (a pontuação desta missão será reduzida)', True)

    def success(self, number, parent, explanation):
        if number not in self.completed:
            self.completed.add(number)
            points = 50 if number in self.hints_used else 80
            self.score += points
            self.save_progress()
        else:
            points = 0
        prefix = f'+{points} pontos. ' if points else 'Missão já concluída. '
        self.feedback(parent, f'EVIDÊNCIA RECUPERADA! {prefix}{explanation}', True)
        self.button(parent, 'CONTINUAR PARA O MAPA', self.show_mission_map, True).pack(anchor='w', padx=25, pady=12)

    def mission_shell(self, number, title, topic, story):
        p = self.clear()
        self.header(p, f'MISSÃO {number:02} // {topic.upper()}')
        panel = self.panel(p, pady=12)
        tk.Label(panel, text=f'MISSÃO {number:02} — {title.upper()}', bg=PANEL, fg=GREEN,
                 font=('Segoe UI', 19, 'bold')).pack(anchor='w', padx=25, pady=(20, 5))
        tk.Label(panel, text=story, bg=PANEL, fg=MUTED, font=('Segoe UI', 10),
                 wraplength=920, justify='left').pack(anchor='w', padx=25, pady=(0, 15))
        progress = ttk.Progressbar(panel, style='CRYPT.Horizontal.TProgressbar', maximum=5,
                                   value=len(self.completed))
        progress.pack(fill='x', padx=25, pady=(0, 12))
        return panel

    # --------------------------- TELAS ------------------------------------
    def show_home(self):
        p = self.clear()
        self.header(p)
        content = self.panel(p, pady=18)
        tk.Label(content, text='INVESTIGAÇÃO DIGITAL // CASO 047', bg=PANEL, fg=CYAN,
                 font=('Consolas', 10, 'bold')).pack(anchor='w', padx=28, pady=(25, 8))
        tk.Label(content, text='Uma mensagem foi interceptada.\nSua missão é descobrir quem está por trás dela.',
                 bg=PANEL, fg=WHITE, font=('Segoe UI', 23, 'bold'), justify='left').pack(anchor='w', padx=28, pady=8)
        tk.Label(content, text='Uma organização sofreu uma invasão. Cinco evidências foram protegidas por técnicas diferentes. '
                              'Recupere os dados, aprenda como cada técnica funciona e reconstrua a sequência dos acontecimentos.',
                 bg=PANEL, fg=MUTED, font=('Segoe UI', 11), wraplength=900,
                 justify='left').pack(anchor='w', padx=28, pady=(4, 18))
        stats = tk.Frame(content, bg=PANEL)
        stats.pack(fill='x', padx=28, pady=8)
        for title, value in [('PONTUAÇÃO', str(self.score)), ('MISSÕES', f'{len(self.completed)}/5'),
                             ('STATUS', 'CONCLUÍDO' if len(self.completed) == 5 else 'EM ANDAMENTO')]:
            card = tk.Frame(stats, bg=PANEL2, padx=18, pady=13)
            card.pack(side='left', padx=(0, 12), fill='x', expand=True)
            tk.Label(card, text=title, bg=PANEL2, fg=MUTED, font=('Consolas', 9)).pack(anchor='w')
            tk.Label(card, text=value, bg=PANEL2, fg=GREEN, font=('Consolas', 17, 'bold')).pack(anchor='w')
        bar = ttk.Progressbar(content, style='CRYPT.Horizontal.TProgressbar', maximum=5, value=len(self.completed))
        bar.pack(fill='x', padx=28, pady=(8, 15))
        tk.Label(content, text='PROTOCOLO DE MISSÕES', bg=PANEL, fg=CYAN,
                 font=('Consolas', 10, 'bold')).pack(anchor='w', padx=28, pady=(10, 8))
        for idx, (name, topic) in enumerate(MISSION_NAMES):
            row = tk.Frame(content, bg=PANEL2, padx=13, pady=9)
            row.pack(fill='x', padx=28, pady=3)
            done = idx in self.completed
            tk.Label(row, text='✓' if done else f'{idx + 1:02}', bg=PANEL2,
                     fg=GREEN if done else CYAN, font=('Consolas', 12, 'bold'), width=4).pack(side='left')
            tk.Label(row, text=name, bg=PANEL2, fg=WHITE, font=('Segoe UI', 10, 'bold')).pack(side='left')
            tk.Label(row, text=topic, bg=PANEL2, fg=MUTED, font=('Segoe UI', 9)).pack(side='right')
        actions = tk.Frame(content, bg=PANEL)
        actions.pack(fill='x', padx=28, pady=20)
        self.button(actions, 'INICIAR / CONTINUAR INVESTIGAÇÃO', self.show_mission_map, True).pack(side='left', padx=(0, 8))
        self.button(actions, 'COMO JOGAR', self.show_instructions).pack(side='left', padx=5)
        self.button(actions, 'REINICIAR PROGRESSO', self.reset_progress).pack(side='right')
        self.footer(p)

    def show_instructions(self):
        p = self.clear()
        self.header(p, 'MANUAL DO ANALISTA')
        panel = self.panel(p, pady=18)
        self.label(panel, 'COMO JOGAR', 20, GREEN, True).pack(anchor='w', padx=25, pady=(25, 12))
        instructions = [
            '1. Abra o mapa de missões e selecione uma missão disponível.',
            '2. Leia o contexto da evidência e observe os dados fornecidos.',
            '3. Resolva o desafio usando o conceito criptográfico apresentado.',
            '4. Clique em verificar. Respostas corretas liberam pontos e a próxima missão.',
            '5. Use dicas se necessário. A dica não impede a conclusão, mas reduz a pontuação.',
            '6. Seu progresso é salvo automaticamente e continua disponível ao reabrir o jogo.',
            '',
            'IMPORTANTE: codificação, criptografia e hash são conceitos diferentes. Binário/hexadecimal representam dados; '
            'criptografia protege o conteúdo com uma chave; hash gera um resumo usado, entre outras coisas, para verificar integridade.'
        ]
        for line in instructions:
            self.label(panel, line, 11, WHITE if line else MUTED).pack(anchor='w', padx=25, pady=5)
        self.button(panel, 'VOLTAR AO MENU', self.show_home, True).pack(anchor='w', padx=25, pady=25)
        self.footer(p)

    def show_mission_map(self):
        p = self.clear()
        self.header(p, 'MAPA DA INVESTIGAÇÃO')
        panel = self.panel(p, pady=18)
        self.label(panel, 'EVIDÊNCIAS RECUPERADAS', 20, GREEN, True).pack(anchor='w', padx=25, pady=(22, 5))
        self.label(panel, 'Conclua uma missão para desbloquear a próxima.', 10, MUTED).pack(anchor='w', padx=25, pady=(0, 15))
        for i, (name, topic) in enumerate(MISSION_NAMES):
            unlocked = i == 0 or (i - 1) in self.completed
            done = i in self.completed
            row = tk.Frame(panel, bg=PANEL2 if unlocked else '#101827', padx=15, pady=12)
            row.pack(fill='x', padx=25, pady=5)
            info = tk.Frame(row, bg=row['bg'])
            info.pack(side='left', fill='x', expand=True)
            tk.Label(info, text=f'MISSÃO {i + 1:02}  •  {topic}', bg=row['bg'],
                     fg=CYAN if unlocked else MUTED, font=('Consolas', 8, 'bold')).pack(anchor='w')
            tk.Label(info, text=name, bg=row['bg'], fg=WHITE if unlocked else MUTED,
                     font=('Segoe UI', 12, 'bold')).pack(anchor='w', pady=2)
            status = 'CONCLUÍDA' if done else ('DISPONÍVEL' if unlocked else 'BLOQUEADA')
            tk.Label(row, text=status, bg=row['bg'], fg=GREEN if done else (YELLOW if unlocked else MUTED),
                     font=('Consolas', 9, 'bold')).pack(side='right', padx=12)
            if unlocked:
                self.button(row, 'REVISAR' if done else 'ABRIR', lambda n=i: self.open_mission(n), not done).pack(side='right')
        self.button(panel, 'VOLTAR AO MENU', self.show_home).pack(anchor='w', padx=25, pady=20)
        self.footer(p)

    def open_mission(self, number):
        methods = [self.mission_caesar, self.mission_vigenere, self.mission_binary,
                   self.mission_crypto, self.mission_hash]
        methods[number]()

    # --------------------------- MISSÃO 1 ---------------------------------
    def mission_caesar(self):
        p = self.mission_shell(1, 'A mensagem interceptada', 'Cifra de César',
            'Um terminal antigo contém a mensagem “FDVD DEHUWD”. O invasor utilizou uma cifra de deslocamento. '
            'Descubra o texto original. A chave informa quantas posições cada letra foi deslocada.')
        self.label(p, 'EVIDÊNCIA:  FDVD DEHUWD', 15, YELLOW, True).pack(anchor='w', padx=25, pady=8)
        self.label(p, 'A mensagem foi criptografada com deslocamento 3.', 10, MUTED).pack(anchor='w', padx=25)
        answer = self.add_entry(p, 'Digite a mensagem descriptografada:')
        def check():
            result = caesar_decrypt('FDVD DEHUWD', 3)
            if answer.get().strip().casefold() == result.casefold():
                self.success(0, p, 'César desloca letras no alfabeto. Para descriptografar, desfazemos o deslocamento.')
            else:
                self.feedback(p, 'Ainda não. Para desfazer +3, volte três posições no alfabeto.')
        self.button(p, 'VERIFICAR EVIDÊNCIA', check, True).pack(anchor='w', padx=25, pady=10)
        self.button(p, 'USAR DICA', lambda: self.hint(0, 'A letra F volta três posições e se torna C.', p)).pack(anchor='w', padx=25)
        self.button(p, 'VOLTAR AO MAPA', self.show_mission_map).pack(anchor='w', padx=25, pady=10)
        self.footer(self.content_frame)

    # --------------------------- MISSÃO 2 ---------------------------------
    def mission_vigenere(self):
        p = self.mission_shell(2, 'A chave perdida', 'Cifra de Vigenère',
            'Uma mensagem foi encontrada no computador de um suspeito. A equipe recuperou a palavra-chave usada '
            'na comunicação. Utilize a chave para revelar o conteúdo.')
        self.label(p, 'TEXTO CRIPTOGRAFADO:  LXFOPVEFRNHR', 14, YELLOW, True).pack(anchor='w', padx=25, pady=8)
        self.label(p, 'CHAVE RECUPERADA: LEMON', 11, CYAN, True).pack(anchor='w', padx=25)
        answer = self.add_entry(p, 'Digite o texto original:')
        def check():
            original = vigenere_transform('LXFOPVEFRNHR', 'LEMON', decrypt=True)
            if answer.get().strip().upper() == original:
                self.success(1, p, 'Vigenère usa uma sequência de deslocamentos derivados de uma palavra-chave.')
            else:
                self.feedback(p, 'Confira como a chave LEMON se repete sobre o texto criptografado.')
        self.button(p, 'DESCRIPTOGRAFAR', check, True).pack(anchor='w', padx=25, pady=10)
        self.button(p, 'USAR DICA', lambda: self.hint(1, 'A mensagem original está em inglês e tem 12 letras, sem espaços.', p)).pack(anchor='w', padx=25)
        self.button(p, 'VOLTAR AO MAPA', self.show_mission_map).pack(anchor='w', padx=25, pady=10)
        self.footer(self.content_frame)

    # --------------------------- MISSÃO 3 ---------------------------------
    def mission_binary(self):
        p = self.mission_shell(3, 'Arquivo corrompido', 'Binário e hexadecimal',
            'Um fragmento de texto foi extraído de um arquivo. Cada grupo de oito bits representa um byte. '
            'Converta as representações binária e hexadecimal para texto e descubra a palavra escondida.')
        word = 'SEGURO'
        binary = to_binary(word)
        hexadecimal = to_hex(word)
        self.label(p, 'SEQUÊNCIA BINÁRIA:', 10, CYAN, True).pack(anchor='w', padx=25, pady=(8, 3))
        self.label(p, binary, 11, YELLOW, True).pack(anchor='w', padx=25, pady=3)
        self.label(p, 'SEQUÊNCIA HEXADECIMAL:', 10, CYAN, True).pack(anchor='w', padx=25, pady=(10, 3))
        self.label(p, hexadecimal, 11, YELLOW, True).pack(anchor='w', padx=25, pady=3)
        answer = self.add_entry(p, 'Qual palavra foi recuperada?')
        def check():
            try:
                decoded_binary = from_binary(binary)
                decoded_hex = from_hex(hexadecimal)
                if answer.get().strip().upper() == decoded_binary == decoded_hex:
                    self.success(2, p, 'Binário e hexadecimal representam dados. Eles não são criptografia por si só.')
                else:
                    self.feedback(p, 'Resposta incorreta. Converta os bytes em caracteres.')
            except ValueError as exc:
                self.feedback(p, str(exc))
        self.button(p, 'RECONSTRUIR ARQUIVO', check, True).pack(anchor='w', padx=25, pady=10)
        self.button(p, 'USAR DICA', lambda: self.hint(2, 'O primeiro byte 01010011 / 53 corresponde à letra S.', p)).pack(anchor='w', padx=25)
        self.button(p, 'VOLTAR AO MAPA', self.show_mission_map).pack(anchor='w', padx=25, pady=10)
        self.footer(self.content_frame)

    # --------------------------- MISSÃO 4 ---------------------------------
    def mission_crypto(self):
        p = self.mission_shell(4, 'Comunicação segura', 'AES e RSA',
            'O invasor deixou um arquivo protegido. Nesta missão, você vai observar uma demonstração de criptografia '
            'simétrica AES e compreender o papel das chaves pública e privada na criptografia RSA.')
        self.label(p, 'DESAFIO: qual alternativa descreve corretamente a criptografia simétrica?',
                   12, WHITE, True).pack(anchor='w', padx=25, pady=(8, 12))
        choice = tk.StringVar(value='')
        for value, text in [
            ('a', 'Usa a mesma chave secreta para criptografar e descriptografar.'),
            ('b', 'Usa obrigatoriamente uma chave pública e outra privada.'),
            ('c', 'Não utiliza chaves.'),
        ]:
            tk.Radiobutton(p, text=text, variable=choice, value=value, bg=PANEL, fg=WHITE,
                           selectcolor=PANEL2, activebackground=PANEL, activeforeground=GREEN,
                           font=('Segoe UI', 10), wraplength=900, justify='left').pack(anchor='w', padx=25, pady=5)
        demo_holder = tk.Frame(p, bg=PANEL)
        def check():
            if choice.get() == 'a':
                self.success(3, p, 'AES é simétrico. RSA é assimétrico: utiliza um par de chaves relacionadas.')
                if CRYPTO_AVAILABLE and not demo_holder.winfo_children():
                    self.crypto_demo(demo_holder)
                    demo_holder.pack(fill='x', padx=0, pady=5)
            else:
                self.feedback(p, 'Simétrica significa que a mesma chave secreta é compartilhada.')
        self.button(p, 'CONFIRMAR', check, True).pack(anchor='w', padx=25, pady=10)
        if not CRYPTO_AVAILABLE:
            self.label(p, 'Para habilitar as demonstrações práticas, instale: pip install -r requirements.txt', 9, YELLOW).pack(anchor='w', padx=25)
        self.button(p, 'USAR DICA', lambda: self.hint(3, 'Simétrica: a mesma chave secreta é usada nos dois sentidos.', p)).pack(anchor='w', padx=25)
        self.button(p, 'VOLTAR AO MAPA', self.show_mission_map).pack(anchor='w', padx=25, pady=10)
        self.footer(self.content_frame)

    def crypto_demo(self, parent):
        box = tk.Frame(parent, bg=PANEL2, padx=12, pady=10)
        box.pack(fill='x', padx=25, pady=8)
        tk.Label(box, text='LABORATÓRIO PRÁTICO — AES (FERNET)', bg=PANEL2, fg=GREEN,
                 font=('Consolas', 10, 'bold')).pack(anchor='w')
        secret = 'A evidência está no servidor norte.'
        key = Fernet.generate_key()
        token = Fernet(key).encrypt(secret.encode('utf-8'))
        recovered = Fernet(key).decrypt(token).decode('utf-8')
        for text, color in [
            ('Texto original: ' + secret, WHITE),
            ('Texto cifrado: ' + token.decode()[:100] + '...', YELLOW),
            ('Após descriptografar: ' + recovered, GREEN),
            ('Fernet utiliza AES-128-CBC com autenticação. A chave deve permanecer secreta.', MUTED),
        ]:
            tk.Label(box, text=text, bg=PANEL2, fg=color, font=('Consolas', 9),
                     wraplength=900, justify='left').pack(anchor='w', pady=3)

        rsa_box = tk.Frame(parent, bg=PANEL2, padx=12, pady=10)
        rsa_box.pack(fill='x', padx=25, pady=8)
        tk.Label(rsa_box, text='LABORATÓRIO PRÁTICO — RSA', bg=PANEL2, fg=GREEN,
                 font=('Consolas', 10, 'bold')).pack(anchor='w')
        try:
            private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            public_key = private_key.public_key()
            message = b'ACESSO AUTORIZADO'
            encrypted = public_key.encrypt(message, rsa_padding.OAEP(
                mgf=rsa_padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(), label=None))
            decrypted = private_key.decrypt(encrypted, rsa_padding.OAEP(
                mgf=rsa_padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(), label=None))
            lines = [
                ('Mensagem original: ACESSO AUTORIZADO', WHITE),
                ('Cifrada com a chave pública: ' + base64.b64encode(encrypted).decode()[:90] + '...', YELLOW),
                ('Recuperada com a chave privada: ' + decrypted.decode(), GREEN),
                ('A chave pública cifra; a chave privada correspondente permite decifrar. RSA-OAEP usa SHA-256.', MUTED),
            ]
            for text, color in lines:
                tk.Label(rsa_box, text=text, bg=PANEL2, fg=color, font=('Consolas', 9),
                         wraplength=900, justify='left').pack(anchor='w', pady=3)
        except Exception as exc:
            tk.Label(rsa_box, text=f'Não foi possível executar a demonstração RSA: {exc}',
                     bg=PANEL2, fg=RED, font=('Segoe UI', 9), wraplength=900).pack(anchor='w')

    # --------------------------- MISSÃO 5 ---------------------------------
    def mission_hash(self):
        p = self.mission_shell(5, 'A prova definitiva', 'Hash SHA-256',
            'A equipe recebeu um arquivo e precisa verificar se seu conteúdo foi alterado. Uma função hash gera um '
            'resumo de tamanho fixo. Mesmo uma pequena mudança no texto costuma produzir um hash muito diferente.')
        original = 'RELATORIO CONFIDENCIAL 047'
        expected = sha256_text(original)
        self.label(p, 'CONTEÚDO DO ARQUIVO: ' + original, 11, YELLOW, True).pack(anchor='w', padx=25, pady=8)
        self.label(p, 'HASH DE REFERÊNCIA (SHA-256):', 10, CYAN, True).pack(anchor='w', padx=25, pady=(8, 3))
        tk.Label(p, text=expected, bg='#0a1324', fg=GREEN, font=('Consolas', 9),
                 wraplength=900, justify='left').pack(anchor='w', padx=25, pady=5, ipady=8)
        answer = self.add_entry(p, 'Digite novamente o conteúdo para verificar sua integridade:')
        def check():
            candidate = sha256_text(answer.get())
            if candidate == expected:
                self.success(4, p, 'Os hashes coincidem. Isso indica que o conteúdo informado corresponde ao original.')
                self.button(p, 'FINALIZAR INVESTIGAÇÃO', self.show_ending, True).pack(anchor='w', padx=25, pady=5)
            else:
                self.feedback(p, 'Os hashes são diferentes. Verifique espaços, letras maiúsculas e caracteres.')
        self.button(p, 'CALCULAR E COMPARAR HASH', check, True).pack(anchor='w', padx=25, pady=10)
        self.button(p, 'USAR DICA', lambda: self.hint(4, 'Digite exatamente: RELATORIO CONFIDENCIAL 047', p)).pack(anchor='w', padx=25)
        self.button(p, 'VOLTAR AO MAPA', self.show_mission_map).pack(anchor='w', padx=25, pady=10)
        self.footer(self.content_frame)

    def show_ending(self):
        p = self.clear()
        self.header(p, 'RELATÓRIO FINAL')
        panel = self.panel(p, pady=25)
        tk.Label(panel, text='INVESTIGAÇÃO CONCLUÍDA', bg=PANEL, fg=GREEN,
                 font=('Segoe UI', 25, 'bold')).pack(anchor='w', padx=30, pady=(35, 12))
        tk.Label(panel, text='As cinco evidências foram analisadas. A equipe conseguiu recuperar as mensagens, '
                          'entender os mecanismos de proteção e verificar a integridade do relatório.',
                 bg=PANEL, fg=WHITE, font=('Segoe UI', 12), wraplength=900,
                 justify='left').pack(anchor='w', padx=30, pady=8)
        tk.Label(panel, text=f'PONTUAÇÃO FINAL: {self.score} / 400', bg=PANEL, fg=CYAN,
                 font=('Consolas', 20, 'bold')).pack(anchor='w', padx=30, pady=20)
        tk.Label(panel, text='RELATÓRIO EDUCACIONAL: você praticou cifras clássicas, representação de dados, '
                          'criptografia simétrica e conceitos de hash. Cifras clássicas são didáticas e não devem '
                          'proteger informações reais.', bg=PANEL, fg=MUTED, font=('Segoe UI', 10),
                 wraplength=900, justify='left').pack(anchor='w', padx=30, pady=8)
        self.button(panel, 'VOLTAR AO MENU', self.show_home, True).pack(anchor='w', padx=30, pady=25)
        self.footer(p)


def main():
    root = tk.Tk()
    CryptbreakApp(root)
    root.mainloop()


if __name__ == '__main__':
    main()
