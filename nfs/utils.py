from datetime import datetime
from xml.etree import ElementTree as ET

from .models import NotaFiscal, Canteiro

# Namespace padrão da NF-e 4.0
NFE_NS = {'nfe': 'http://www.portalfiscal.inf.br/nfe'}


def _get_text(elem, path):
    """Atalho pra pegar texto de um path XPath dentro do namespace da NF-e."""
    if elem is None:
        return None
    found = elem.find(path, NFE_NS)
    return found.text.strip() if found is not None and found.text is not None else None


def _parse_datetime_iso(value: str):
    """Converte '2025-11-14T22:56:00-03:00' em datetime do Python."""
    if not value:
        return None
    try:
        # fromisoformat entende '2025-11-14T22:56:00-03:00'
        return datetime.fromisoformat(value)
    except Exception:
        return None


def _extrair_endereco_entrega_infCpl(inf_cpl: str):
    """
    Pega do texto de infCpl o endereço de entrega.
    Exemplo:
    '... Endereco de Entrega: RODOVIA MG 443, KM 07, FAZENDA DO CADETE, OURO BRANCO/MG Bairro: ZONA RURAL Municipio: OURO BRANCO, MG CEP: 36420000 NUM.CONTRATO: ...'
    Pega tudo entre 'Endereco de Entrega:' e 'NUM.CONTRATO:' ou 'Valor Aproximado', se existir.
    """
    if not inf_cpl:
        return None

    inicio = inf_cpl.find('Endereco de Entrega:')
    if inicio == -1:
        return None

    sub = inf_cpl[inicio + len('Endereco de Entrega:') :]

    stop_markers = ['NUM.CONTRATO', 'Valor Aproximado']
    fim = len(sub)
    for marker in stop_markers:
        idx = sub.find(marker)
        if idx != -1 and idx < fim:
            fim = idx

    endereco = sub[:fim].strip()
    return endereco or None


def criar_nf_a_partir_do_xml(xml_str: str, chave_acesso: str, nome_canteiro: str) -> NotaFiscal:
    """
    Recebe o XML (string), chave de acesso e o nome do canteiro,
    extrai as info principais e cria ou atualiza uma NotaFiscal no banco.
    """

    # limpa espaços e qualquer lixo antes da primeira tag XML
    xml_str = xml_str.lstrip()
    first_lt = xml_str.find("<")
    if first_lt > 0:
        xml_str = xml_str[first_lt:]

    # Carrega XML
    root = ET.fromstring(xml_str)

    # NFe está dentro de <NFe>
    nfe_elem = root.find('nfe:NFe', NFE_NS)
    if nfe_elem is None:
        # alguns XMLs podem vir só com <NFe> como root
        if root.tag.endswith('NFe'):
            nfe_elem = root
        else:
            raise ValueError('Elemento NFe não encontrado no XML')

    inf_nfe = nfe_elem.find('nfe:infNFe', NFE_NS)
    if inf_nfe is None:
        raise ValueError('Elemento infNFe não encontrado no XML')

    # ide
    ide = inf_nfe.find('nfe:ide', NFE_NS)
    numero = _get_text(ide, 'nfe:nNF')
    serie = _get_text(ide, 'nfe:serie')
    dh_emi = _get_text(ide, 'nfe:dhEmi')
    dh_saida = _get_text(ide, 'nfe:dhSaiEnt')

    data_emissao = _parse_datetime_iso(dh_emi) if dh_emi else None
    data_saida = _parse_datetime_iso(dh_saida) if dh_saida else None

    # emitente (fornecedor)
    emit = inf_nfe.find('nfe:emit', NFE_NS)
    nome_fornecedor = _get_text(emit, 'nfe:xNome')
    nome_fantasia_fornecedor = _get_text(emit, 'nfe:xFant')
    cnpj_fornecedor = _get_text(emit, 'nfe:CNPJ')

    # destinatário
    dest = inf_nfe.find('nfe:dest', NFE_NS)
    nome_destinatario = _get_text(dest, 'nfe:xNome') if dest is not None else None
    cnpj_destinatario = _get_text(dest, 'nfe:CNPJ') if dest is not None else None

    # item principal (primeiro <det>)
    det = inf_nfe.find('nfe:det', NFE_NS)
    descricao_item = None
    quantidade = None
    valor_unitario = None
    valor_total_item = None

    if det is not None:
        prod = det.find('nfe:prod', NFE_NS)
        if prod is not None:
            descricao_item = _get_text(prod, 'nfe:xProd')
            q_com = _get_text(prod, 'nfe:qCom')
            v_un_com = _get_text(prod, 'nfe:vUnCom')
            v_prod = _get_text(prod, 'nfe:vProd')

            quantidade = float(q_com.replace(',', '.')) if q_com else None
            valor_unitario = float(v_un_com.replace(',', '.')) if v_un_com else None
            valor_total_item = float(v_prod.replace(',', '.')) if v_prod else None

    # totais
    total = inf_nfe.find('nfe:total', NFE_NS)
    valor_total_nf = None
    if total is not None:
        icms_tot = total.find('nfe:ICMSTot', NFE_NS)
        if icms_tot is not None:
            v_nf = _get_text(icms_tot, 'nfe:vNF')
            valor_total_nf = float(v_nf.replace(',', '.')) if v_nf else None

    # transporte / peso líquido
    peso_liquido = None
    transp = inf_nfe.find('nfe:transp', NFE_NS)
    if transp is not None:
        vol = transp.find('nfe:vol', NFE_NS)
        if vol is not None:
            p_l = _get_text(vol, 'nfe:pesoL')
            peso_liquido = float(p_l.replace(',', '.')) if p_l else None

    # infCpl -> endereço de entrega
    inf_adic = inf_nfe.find('nfe:infAdic', NFE_NS)
    endereco_entrega = None
    if inf_adic is not None:
        inf_cpl_text = _get_text(inf_adic, 'nfe:infCpl')
        endereco_entrega = _extrair_endereco_entrega_infCpl(inf_cpl_text) if inf_cpl_text else None

    # garante o canteiro
    canteiro, _ = Canteiro.objects.get_or_create(nome=nome_canteiro)

    # cria ou atualiza NF
    nf, created = NotaFiscal.objects.update_or_create(
        chave_acesso=chave_acesso,
        defaults={
            'canteiro': canteiro,
            'numero': numero,
            'serie': serie,
            'data_emissao': data_emissao,
            'data_saida': data_saida,
            'nome_fornecedor': nome_fornecedor,
            'nome_fantasia_fornecedor': nome_fantasia_fornecedor,
            'cnpj_fornecedor': cnpj_fornecedor,
            'nome_destinatario': nome_destinatario,
            'cnpj_destinatario': cnpj_destinatario,
            'descricao_item': descricao_item,
            'quantidade': quantidade,
            'valor_unitario': valor_unitario,
            'valor_total_item': valor_total_item,
            'valor_total_nf': valor_total_nf,
            'peso_liquido': peso_liquido,
            'endereco_entrega': endereco_entrega,
        }
    )

    return nf
