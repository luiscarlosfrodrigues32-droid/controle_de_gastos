#!/usr/bin/env python
# coding: utf-8

# In[3]:


import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkcalendar import DateEntry
import csv
import os
import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch

# Nome do arquivo onde os dados serão salvos
NOME_ARQUIVO = 'fluxo_de_caixa_dados.csv'


class AppFluxoDeCaixa:
    def __init__(self, root):
        self.root = root
        self.root.title("💰 Controle de Gastos - Essencial")
        self.root.geometry("1500x600")
        self.root.configure(bg="#f0f0f0")

        # Configura frames de layout
        self.frame_entrada = tk.Frame(root, bg="#d9e3f0", padx=10, pady=10, relief=tk.GROOVE, borderwidth=2)
        self.frame_entrada.pack(pady=10, padx=10, fill="x")

        # Frame da tabela modificado para conter o label de dica
        self.frame_tabela = tk.Frame(root, bg="#f0f0f0")
        self.frame_tabela.pack(pady=5, padx=10, fill="both", expand=True)

        self.frame_saldo = tk.Frame(root, bg="#f0f0f0")
        self.frame_saldo.pack(pady=10, padx=10, fill="x")

        # Variáveis ESSENCIAIS
        self.saldo_var = tk.StringVar(value="R$ 0,00")
        self.total_receita_bruta_var = tk.StringVar(value="R$ 0,00")
        self.total_despesa_bruta_var = tk.StringVar(value="R$ 0,00")
        self.total_despesa_pendente_var = tk.StringVar(value="R$ 0,00")

        # CAMPO RECEITA ATUAL (Realizado: Receita Paga - Despesa Paga)
        self.receita_atual_var = tk.StringVar(value="R$ 0,00")

        # Referências para os Labels de valor
        self.label_saldo_valor = None
        self.label_receita_atual_valor = None

        # Variáveis para a edição de célula
        self.editor_aberto = None

        # Variáveis de coluna
        self.coluna_data_id = "#1"
        self.coluna_valor_id = "#3"
        self.coluna_status_id = "#5"

        self.criar_widgets_entrada()
        self.criar_widgets_tabela()
        self.criar_widgets_saldo()

        # Mapeamento de eventos:
        self.tree.bind('<Double-1>', self.alternar_status_ou_editar_valor)
        self.carregar_dados()

    def criar_widgets_entrada(self):
        # 1. Data
        tk.Label(self.frame_entrada, text="Data:", bg="#d9e3f0").grid(row=0, column=0, padx=5, pady=5, sticky="w")

        self.entry_data = DateEntry(self.frame_entrada, width=10, background='darkblue',
                                    foreground='white', borderwidth=2, date_pattern='dd/mm/yyyy',
                                    locale='pt_BR')
        self.entry_data.grid(row=0, column=1, padx=5, pady=5)

        # 2. Descrição
        tk.Label(self.frame_entrada, text="Descrição:", bg="#d9e3f0").grid(row=0, column=2, padx=5, pady=5, sticky="w")
        self.entry_descricao = tk.Entry(self.frame_entrada, width=50)
        self.entry_descricao.grid(row=0, column=3, padx=5, pady=5)

        # 3. Valor
        tk.Label(self.frame_entrada, text="Valor (R$):", bg="#d9e3f0").grid(row=0, column=4, padx=5, pady=5, sticky="w")
        self.entry_valor = tk.Entry(self.frame_entrada, width=12)
        self.entry_valor.grid(row=0, column=5, padx=5, pady=5)

        # 4. Tipo (Receita/Despesa)
        tk.Label(self.frame_entrada, text="Tipo:", bg="#d9e3f0").grid(row=0, column=6, padx=5, pady=5, sticky="w")
        opcoes_tipo = ["Receita", "Despesa"]
        self.combobox_tipo = ttk.Combobox(self.frame_entrada, values=opcoes_tipo, state="readonly", width=8)
        self.combobox_tipo.set(opcoes_tipo[0])
        self.combobox_tipo.grid(row=0, column=7, padx=5, pady=5)

        # 5. Status (Pago/Pendente)
        tk.Label(self.frame_entrada, text="Status:", bg="#d9e3f0").grid(row=0, column=8, padx=5, pady=5, sticky="w")
        opcoes_status = ["Pago", "Pendente"]
        self.combobox_status_entrada = ttk.Combobox(self.frame_entrada, values=opcoes_status, state="readonly",
                                                     width=20)
        self.combobox_status_entrada.set(opcoes_status[0])
        self.combobox_status_entrada.grid(row=0, column=9, padx=5, pady=5)

        # 6. Botão Adicionar
        button_adicionar = tk.Button(self.frame_entrada, text="Adicionar", command=self.adicionar_transacao,
                                     bg="#4CAF50", fg="white", font=("Arial", 9, "bold"))
        button_adicionar.grid(row=0, column=10, padx=15, pady=5, ipadx=10, ipady=2)

        self.frame_entrada.grid_columnconfigure(3, weight=1)

    def criar_widgets_tabela(self):

        # --- LABEL DE INSTRUÇÃO ATUALIZADO ---
        tk.Label(self.frame_tabela,
                  text="DICA: Dê duplo clique na coluna DATA e/ou VALOR para editar, ou na coluna STATUS para alternar (Pago/Pendente). Atualize o status para 'Pago' assim que o pagamento ou recebimento ocorrer.",
                  fg="#4F4F4F",
                  bg="#f0f0f0",
                  font=("Arial", 9, "italic", "bold")).pack(pady=(0, 5), anchor="w")

        colunas = ("Data", "Descrição", "Valor", "Tipo", "Status")
        self.tree = ttk.Treeview(self.frame_tabela, columns=colunas, show="headings")

        # Configuração de cabeçalhos
        self.tree.heading("Data", text="DATA DE VENCIMENTO", anchor="w")
        self.tree.heading("Descrição", text="DESCRIÇÃO", anchor="w")
        self.tree.heading("Valor", text="VALOR", anchor="e")
        self.tree.heading("Tipo", text="TIPO", anchor="center")
        self.tree.heading("Status", text="STATUS", anchor="center")

        # Variável de coluna já definida no __init__
        # self.coluna_valor_id = "#3" 

        self.tree.column("Data", width=150, stretch=tk.NO)
        self.tree.column("Descrição", width=300, anchor="w")
        self.tree.column("Valor", width=120, anchor="e")
        self.tree.column("Tipo", width=80, anchor="center")
        self.tree.column("Status", width=90, anchor="center", stretch=tk.NO)

        scroll_y = ttk.Scrollbar(self.frame_tabela, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll_y.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scroll_y.pack(side="right", fill="y")

        # --- CONFIGURAÇÃO DE CORES (Tags) ---
        self.tree.tag_configure('receita', background='#D9E3F0', foreground='blue')
        self.tree.tag_configure('despesa', background='#F0D9E3', foreground='#8B0000')

        # Tags de Status para cor do texto.
        self.tree.tag_configure('pago_status', foreground='green', font=('Arial', 9, 'bold'))
        self.tree.tag_configure('pendente_status', foreground='red', font=('Arial', 9, 'bold'))

    def criar_widgets_saldo(self):

        self.frame_metricas = tk.Frame(self.frame_saldo, bg="#f0f0f0")
        self.frame_metricas.pack(side="left", padx=10)

        # 1. Receita Total (Bruta)
        tk.Label(self.frame_metricas, text="Receita Total (Bruta):", bg="#f0f0f0", font=("Arial", 10)).pack(side="left",
                                                                                                               padx=(0, 5))
        tk.Label(self.frame_metricas, textvariable=self.total_receita_bruta_var,
                  bg="#f0f0f0", fg="#008000", font=("Arial", 11, "bold")).pack(side="left", padx=(0, 20))

        # 2. Despesa Total (Bruta)
        tk.Label(self.frame_metricas, text="Despesa Total (Bruta):", bg="#f0f0f0", font=("Arial", 10)).pack(side="left",
                                                                                                               padx=(0, 5))
        tk.Label(self.frame_metricas, textvariable=self.total_despesa_bruta_var,
                  bg="#f0f0f0", fg="#8B0000", font=("Arial", 11, "bold")).pack(side="left", padx=(0, 20))

        # CAMPO RECEITA ATUAL (REALIZADA)
        tk.Label(self.frame_metricas, text="| RECEITA ATUAL:", bg="#f0f0f0", font=("Arial", 10, "bold")).pack(
            side="left", padx=(20, 5))
        self.label_receita_atual_valor = tk.Label(self.frame_metricas, textvariable=self.receita_atual_var,
                                                    bg="#f0f0f0", font=("Arial", 12, "bold"))
        self.label_receita_atual_valor.pack(side="left", padx=(0, 30))

        # 4. Despesa a Pagar (Pendente)
        tk.Label(self.frame_metricas, text="| A Pagar:", bg="#f0f0f0", font=("Arial", 10, "bold")).pack(side="left",
                                                                                                        padx=(20, 5))
        tk.Label(self.frame_metricas, textvariable=self.total_despesa_pendente_var,
                  bg="#f0f0f0", fg="#B22222", font=("Arial", 11)).pack(side="left", padx=(0, 20))

        # 3. Saldo Atual (Projetado)
        tk.Label(self.frame_metricas, text="| SALDO PROJETADO:", bg="#f0f0f0", font=("Arial", 10, "bold")).pack(
            side="left", padx=(20, 5))
        self.label_saldo_valor = tk.Label(self.frame_metricas, textvariable=self.saldo_var,
                                            bg="#f0f0f0", font=("Arial", 12, "bold"))
        self.label_saldo_valor.pack(side="left", padx=(0, 30))

        # --- Botão Gerar Relatório PDF (ATUALIZADO) ---
        button_relatorio = tk.Button(self.frame_saldo, text="Gerar PDF 📰", command=self.gerar_relatorio_pdf,
                                     bg="#B22222", fg="white", font=("Arial", 9, "bold"))
        button_relatorio.pack(side="right", padx=10, ipadx=5, ipady=2)

        # Botão para deletar item selecionado
        button_deletar = tk.Button(self.frame_saldo, text="Deletar Selecionado", command=self.deletar_transacao,
                                   bg="#FF6347", fg="white", font=("Arial", 9, "bold"))
        button_deletar.pack(side="right", padx=10, ipadx=5, ipady=2)

    def formatar_valor(self, valor_float):
        """Formata um float para string no formato monetário R$ X.XXX,XX"""
        if valor_float == 0.0:
            return "R$ 0,00"
        return f"R$ {valor_float:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    def calcular_saldo(self):
        # Acumuladores
        total_receita_bruta = 0.0
        total_despesa_bruta = 0.0
        total_receita_paga = 0.0
        total_despesa_paga = 0.0
        total_despesa_pendente = 0.0

        for item_id in self.tree.get_children():
            valores = self.tree.item(item_id, 'values')
            if len(valores) != 5: continue

            status_transacao = valores[4]
            tipo = valores[3]
            valor_limpo_str = valores[2].replace('R$', '').replace('.', '').replace(',', '.').strip()

            try:
                valor = float(valor_limpo_str)
            except ValueError:
                continue

            if tipo == "Receita":
                total_receita_bruta += valor
                if status_transacao == "Pago":
                    total_receita_paga += valor

            elif tipo == "Despesa":
                total_despesa_bruta += valor
                if status_transacao == "Pago":
                    total_despesa_paga += valor
                if status_transacao == "Pendente":
                    total_despesa_pendente += valor

        # --- ATUALIZAÇÃO DAS MÉTRICAS ---
        self.total_receita_bruta_var.set(self.formatar_valor(total_receita_bruta))
        self.total_despesa_bruta_var.set(self.formatar_valor(total_despesa_bruta))
        self.total_despesa_pendente_var.set(self.formatar_valor(total_despesa_pendente))

        receita_atual = total_receita_paga - total_despesa_paga
        receita_atual_formatada = self.formatar_valor(receita_atual)
        cor_receita_atual = "green" if receita_atual >= 0 else "red"
        self.receita_atual_var.set(receita_atual_formatada)
        if self.label_receita_atual_valor:
            self.label_receita_atual_valor.config(fg=cor_receita_atual)

        saldo_projetado = receita_atual - total_despesa_pendente
        saldo_formatado = self.formatar_valor(saldo_projetado)
        cor_saldo = "green" if saldo_projetado >= 0 else "red"

        self.saldo_var.set(saldo_formatado)
        if self.label_saldo_valor:
            self.label_saldo_valor.config(fg=cor_saldo)

    # 📌 FUNÇÃO ALTERADA AQUI: Adicionado a conversão para datetime
    def ordenar_tabela(self):
        """Coleta, ordena por Tipo e depois por Data (corretamente como data), e reinseri os dados na Treeview, aplicando as tags de cor."""
        item_ids = self.tree.get_children()
        dados_para_ordenar = []
        formato_data = '%d/%m/%Y'

        for item_id in item_ids:
            valores = self.tree.item(item_id, 'values')

            # Tenta converter a string da data para um objeto datetime
            try:
                data_obj = datetime.datetime.strptime(valores[0], formato_data).date()
            except ValueError:
                # Se a data for inválida, usa uma data mínima ou a data de hoje como fallback
                data_obj = datetime.date.min 

            # O critério de ordenação será (Tipo, Objeto Data)
            dados_para_ordenar.append((valores[3], data_obj, valores))

        # Ordena: 1º por Tipo (ordem alfabética, Receita antes de Despesa), 2º por Data (do mais antigo para o mais novo)
        dados_ordenados = sorted(dados_para_ordenar, key=lambda x: (x[0], x[1]), reverse=False)

        for item in item_ids:
            self.tree.delete(item)

        for tipo, data_obj, valores in dados_ordenados:
            tag_list = [tipo.lower()]
            status = valores[4]
            status_tag = f"{status.lower()}_status"
            tag_list.append(status_tag)
            self.tree.insert("", tk.END, values=valores, tags=tuple(tag_list))

    def iniciar_edicao_data(self, event):
        """Inicia a edição de data usando um DateEntry flutuante."""
        if self.editor_aberto:
            # Se houver outro editor aberto, tenta finalizar (útil se o foco for perdido)
            if hasattr(self.editor_aberto, 'coluna_indice'):
                if self.editor_aberto.coluna_indice == 0:
                    self.finalizar_edicao_data(None)
                elif self.editor_aberto.coluna_indice == 2:
                    self.finalizar_edicao_valor(None)
            else:
                 self.editor_aberto.destroy()
                 self.editor_aberto = None
            return

        regiao = self.tree.identify("region", event.x, event.y)
        if regiao != "cell": return

        coluna_id = self.tree.identify_column(event.x)
        item_id = self.tree.identify_row(event.y)

        # Garante que a coluna de data (#1) foi clicada
        if coluna_id != self.coluna_data_id: return

        bbox = self.tree.bbox(item_id, coluna_id)
        if not bbox: return

        x, y, width, height = bbox

        data_atual_str = self.tree.item(item_id, 'values')[0]

        # Tenta converter para um objeto datetime para setar no DateEntry
        try:
            data_obj = datetime.datetime.strptime(data_atual_str, '%d/%m/%Y').date()
        except ValueError:
            data_obj = datetime.date.today() # Valor padrão em caso de erro

        # Cria o DateEntry flutuante
        self.editor_aberto = DateEntry(self.tree, width=10, background='darkblue',
                                        foreground='white', borderwidth=2, date_pattern='dd/mm/yyyy',
                                        locale='pt_BR', justify='center')

        # Posiciona e configura
        self.editor_aberto.place(x=x, y=y, width=width, height=height)
        self.editor_aberto.set_date(data_obj) # Define a data atual da célula
        self.editor_aberto.focus_set()

        # Armazena referências para uso na finalização
        self.editor_aberto.item_id = item_id
        self.editor_aberto.coluna_indice = 0 # 0 é o índice da coluna "Data"

        self.editor_aberto.bind('<Return>', self.finalizar_edicao_data)
        self.editor_aberto.bind('<FocusOut>', self.finalizar_edicao_data)

    def finalizar_edicao_data(self, event):
        """Finaliza a edição da Data, salva e atualiza a Treeview."""
        if not self.editor_aberto: return

        novo_data_str = self.editor_aberto.get()
        item_id = self.editor_aberto.item_id
        coluna_indice = self.editor_aberto.coluna_indice

        # Validação de formato (O widget DateEntry já ajuda, mas garante consistência)
        try:
            # Tenta converter para o formato esperado (dd/mm/yyyy) para verificar a validade
            datetime.datetime.strptime(novo_data_str, '%d/%m/%Y')
        except ValueError:
            messagebox.showerror("Erro de Data", "Formato de data inválido. Use DD/MM/AAAA.")
            self.editor_aberto.destroy()
            self.editor_aberto = None
            return

        self.editor_aberto.destroy()
        self.editor_aberto = None

        valores_atuais = list(self.tree.item(item_id, 'values'))
        valores_atuais[coluna_indice] = novo_data_str

        self.tree.item(item_id, values=valores_atuais)

        self.salvar_dados()
        self.calcular_saldo()
        self.ordenar_tabela() # Reordenar para refletir a nova data

    def iniciar_edicao_valor(self, event):
        # ... (Código da edição de valor)
        if self.editor_aberto:
            # Se houver outro editor aberto, tenta finalizar
            if hasattr(self.editor_aberto, 'coluna_indice'):
                if self.editor_aberto.coluna_indice == 0:
                    self.finalizar_edicao_data(None)
                elif self.editor_aberto.coluna_indice == 2:
                    self.finalizar_edicao_valor(None)
            else:
                 self.editor_aberto.destroy()
                 self.editor_aberto = None
            return

        regiao = self.tree.identify("region", event.x, event.y)
        if regiao != "cell": return

        coluna_id = self.tree.identify_column(event.x)
        item_id = self.tree.identify_row(event.y)

        if coluna_id != self.coluna_valor_id: return

        bbox = self.tree.bbox(item_id, coluna_id)
        if not bbox: return

        x, y, width, height = bbox

        valor_formatado = self.tree.item(item_id, 'values')[2]
        valor_limpo_str = valor_formatado.replace('R$', '').replace('.', '').replace(',', '.').strip()

        self.editor_aberto = tk.Entry(self.tree, width=width, font=('Arial', 10), justify='right')
        self.editor_aberto.place(x=x, y=y, width=width, height=height)
        self.editor_aberto.insert(0, valor_limpo_str.replace('.', ','))
        self.editor_aberto.focus_set()

        self.editor_aberto.item_id = item_id
        self.editor_aberto.coluna_indice = 2

        self.editor_aberto.bind('<Return>', self.finalizar_edicao_valor)
        self.editor_aberto.bind('<FocusOut>', self.finalizar_edicao_valor)

    def finalizar_edicao_valor(self, event):
        # ... (Código da finalização da edição de valor)
        if not self.editor_aberto: return

        novo_valor_str = self.editor_aberto.get().replace(',', '.')
        item_id = self.editor_aberto.item_id
        coluna_indice = self.editor_aberto.coluna_indice

        try:
            novo_valor_float = float(novo_valor_str)
        except ValueError:
            messagebox.showerror("Erro de Valor", "Valor inválido. Por favor, insira um número.")
            self.editor_aberto.destroy()
            self.editor_aberto = None
            return

        self.editor_aberto.destroy()
        self.editor_aberto = None

        valores_atuais = list(self.tree.item(item_id, 'values'))
        novo_valor_formatado = self.formatar_valor(novo_valor_float)

        valores_atuais[coluna_indice] = novo_valor_formatado
        self.tree.item(item_id, values=valores_atuais)

        self.salvar_dados()
        self.calcular_saldo()

    def alternar_status_ou_editar_valor(self, event):
        """Gerencia o clique duplo para edição de Data, Valor ou Status."""
        coluna_id = self.tree.identify_column(event.x)

        if coluna_id == self.coluna_data_id:
            self.iniciar_edicao_data(event) 
        elif coluna_id == self.coluna_valor_id:
            self.iniciar_edicao_valor(event)
        elif coluna_id == self.coluna_status_id:
            self.alternar_status_transacao(event)

    def alternar_status_transacao(self, event):
        item_selecionado = self.tree.selection()
        if not item_selecionado: return
        item = item_selecionado[0]
        valores_atuais = list(self.tree.item(item, 'values'))
        status_atual = valores_atuais[4]
        novo_status = "Pendente" if status_atual == "Pago" else "Pago"
        valores_atuais[4] = novo_status
        current_tags = list(self.tree.item(item, 'tags'))
        if 'pago_status' in current_tags: current_tags.remove('pago_status')
        if 'pendente_status' in current_tags: current_tags.remove('pendente_status')
        status_tag = f"{novo_status.lower()}_status"
        current_tags.append(status_tag)
        self.tree.item(item, values=valores_atuais, tags=tuple(current_tags))
        self.salvar_dados()
        self.calcular_saldo()

    def deletar_transacao(self):
        selecionado = self.tree.selection()
        if not selecionado:
            messagebox.showwarning("Atenção", "Selecione uma transação para deletar.")
            return
        confirmar = messagebox.askyesno("Confirmar", "Deseja realmente deletar a transação selecionada?")
        if confirmar:
            for item in selecionado:
                self.tree.delete(item)
            self.salvar_dados()
            self.calcular_saldo()
            self.ordenar_tabela()

    def adicionar_transacao(self):
        data = self.entry_data.get()
        descricao = self.entry_descricao.get()
        valor_str = self.entry_valor.get().replace(',', '.')
        tipo = self.combobox_tipo.get()
        status = self.combobox_status_entrada.get()

        if not all([data, descricao, valor_str, tipo, status]):
            messagebox.showerror("Erro de Entrada", "Todos os campos devem ser preenchidos.")
            return

        try:
            valor_float = float(valor_str)
        except ValueError:
            messagebox.showerror("Erro de Valor", "O valor inserido não é um número válido.")
            return

        valor_formatado = self.formatar_valor(valor_float)
        tag_list = [tipo.lower()]
        status_tag = f"{status.lower()}_status"
        tag_list.append(status_tag)

        self.tree.insert("", tk.END, values=(data, descricao, valor_formatado, tipo, status), tags=tuple(tag_list))
        self.salvar_dados()
        self.calcular_saldo()
        self.ordenar_tabela()
        self.entry_descricao.delete(0, tk.END)
        self.entry_valor.delete(0, tk.END)
        self.entry_data.set_date(datetime.date.today())

    def carregar_dados(self):
        if not os.path.exists(NOME_ARQUIVO):
            self.calcular_saldo()
            return

        for i in self.tree.get_children():
            self.tree.delete(i)

        try:
            with open(NOME_ARQUIVO, mode='r', newline='', encoding='utf-8') as file:
                reader = csv.reader(file)
                next(reader, None)

                for row in reader:
                    if len(row) == 5:
                        tipo = row[3]
                        status = row[4]
                        tag_list = [tipo.lower()]
                        status_tag = f"{status.lower()}_status"
                        tag_list.append(status_tag)
                        self.tree.insert("", tk.END, values=row, tags=tuple(tag_list))

            self.calcular_saldo()
            self.ordenar_tabela()

        except Exception as e:
            messagebox.showerror("Erro", f"Não foi possível carregar os dados: {e}")

    def salvar_dados(self):
        dados = [("Data", "Descrição", "Valor", "Tipo", "Status")]

        for item_id in self.tree.get_children():
            valores = self.tree.item(item_id, 'values')
            dados.append(valores)

        try:
            with open(NOME_ARQUIVO, mode='w', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                writer.writerows(dados)
        except Exception as e:
            messagebox.showerror("Erro", f"Não foi possível salvar os dados: {e}")

    def gerar_relatorio_pdf(self):
        """
        Gera um relatório financeiro em PDF usando a biblioteca ReportLab,
        incluindo resumo e detalhes da transação.
        """

        # 1. Solicitar onde salvar o arquivo
        filepath = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            initialfile=f"Relatorio_Fluxo_de_Caixa_{datetime.date.today().strftime('%Y%m%d')}.pdf",
            filetypes=[("Arquivos PDF", "*.pdf"), ("Todos os arquivos", "*.*")]
        )

        if not filepath:
            return  # Cancelado pelo usuário

        try:
            doc = SimpleDocTemplate(filepath, pagesize=letter)
            story = []
            styles = getSampleStyleSheet()

            # --- 1. Título ---
            title = f"Relatório de Fluxo de Caixa - {datetime.date.today().strftime('%d/%m/%Y')}"
            story.append(Paragraph(title, styles['Title']))
            story.append(Spacer(1, 0.5 * inch))

            # --- 2. Resumo Financeiro ---
            story.append(Paragraph("Resumo Financeiro:", styles['h2']))
            story.append(Spacer(1, 0.2 * inch))

            resumo_data = [
                ["Métrica", "Valor"],
                ["Receita Total (Bruta)", self.total_receita_bruta_var.get()],
                ["Despesa Total (Bruta)", self.total_despesa_bruta_var.get()],
                ["Receita Atual (Realizada)", self.receita_atual_var.get()],
                ["Despesa a Pagar (Pendente)", self.total_despesa_pendente_var.get()],
                ["SALDO PROJETADO", self.saldo_var.get()],
            ]

            t = Table(resumo_data, colWidths=[2.5 * inch, 2.5 * inch])
            t.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
            ]))
            story.append(t)
            story.append(Spacer(1, 0.5 * inch))

            # --- 3. Detalhes das Transações ---
            story.append(Paragraph("Detalhes das Transações:", styles['h2']))
            story.append(Spacer(1, 0.2 * inch))

            # Coleta de dados da Treeview
            transacoes_data = [("Data", "Descrição", "Valor", "Tipo", "Status")]
            for item_id in self.tree.get_children():
                transacoes_data.append(self.tree.item(item_id, 'values'))

            # Configuração da Tabela de Detalhes
            col_widths = [0.8 * inch, 2.5 * inch, 1.0 * inch, 0.8 * inch, 0.8 * inch]
            t_detalhes = Table(transacoes_data, colWidths=col_widths)

            t_detalhes.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('ALIGN', (1, 0), (1, -1), 'LEFT'),  # Descrição à esquerda
                ('ALIGN', (2, 0), (2, -1), 'RIGHT'),  # Valor à direita
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
            ]))
            story.append(t_detalhes)

            # --- 4. Geração do Documento ---
            doc.build(story)

            messagebox.showinfo("Sucesso", f"Relatório PDF gerado com sucesso em:\n{filepath}")

        except ImportError:
            messagebox.showerror("Erro de Biblioteca",
                                 "A biblioteca 'ReportLab' não está instalada. Execute 'pip install reportlab' no terminal.")
        except Exception as e:
            messagebox.showerror("Erro de Geração", f"Não foi possível gerar o PDF:\n{e}")


# --- Execução da Aplicação ---
if __name__ == "__main__":
    try:
        from tkcalendar import DateEntry
    except ImportError:
        class DateEntry(tk.Entry):
            def __init__(self, master=None, **kw):
                super().__init__(master, **kw)
                self.insert(0, datetime.date.today().strftime('%d/%m/%Y'))

    root = tk.Tk()
    app = AppFluxoDeCaixa(root)
    root.mainloop()


# In[ ]:




