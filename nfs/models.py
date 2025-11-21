from django.db import models


class Canteiro(models.Model):
    nome = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.nome


class NotaFiscal(models.Model):
    # Relação com o canteiro (um canteiro tem várias NFs)
    canteiro = models.ForeignKey(Canteiro, on_delete=models.PROTECT, related_name='notas')

    # Identificação básica
    chave_acesso = models.CharField(max_length=44, unique=True)
    numero = models.CharField(max_length=20, blank=True, null=True)
    serie = models.CharField(max_length=10, blank=True, null=True)

    # Datas
    data_emissao = models.DateTimeField(blank=True, null=True)
    data_saida = models.DateTimeField(blank=True, null=True)

    # Fornecedor
    nome_fornecedor = models.CharField(max_length=255, blank=True, null=True)
    nome_fantasia_fornecedor = models.CharField(max_length=255, blank=True, null=True)
    cnpj_fornecedor = models.CharField(max_length=20, blank=True, null=True)

    # Destinatário (opcional – útil pra conferência)
    nome_destinatario = models.CharField(max_length=255, blank=True, null=True)
    cnpj_destinatario = models.CharField(max_length=20, blank=True, null=True)

    # Dados do item principal (por enquanto vamos pegar 1 item)
    descricao_item = models.TextField(blank=True, null=True)
    quantidade = models.DecimalField(max_digits=15, decimal_places=4, blank=True, null=True)
    valor_unitario = models.DecimalField(max_digits=15, decimal_places=4, blank=True, null=True)
    valor_total_item = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)

    # Totais da nota
    valor_total_nf = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    peso_liquido = models.DecimalField(max_digits=15, decimal_places=3, blank=True, null=True)

    # Endereço de entrega (texto livre extraído do infCpl)
    endereco_entrega = models.TextField(blank=True, null=True)

    # Controle
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'NF {self.numero} - {self.nome_fantasia_fornecedor or self.nome_fornecedor} ({self.canteiro})'
