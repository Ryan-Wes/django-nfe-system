from django.shortcuts import render

# Create your views here.
from django.http import JsonResponse

def lancar_nf_page(request):
    return render(request, "nfs/lancar_nf.html")


def api_teste(request):
    return JsonResponse({"status": "ok", "mensagem": "API funcionando"})

from django.views.decorators.csrf import csrf_exempt
import json
from pathlib import Path
from .utils import criar_nf_a_partir_do_xml

@csrf_exempt
def registrar_nf(request):
    if request.method != "POST":
        return JsonResponse({"erro": "Use POST"}, status=405)

    try:
        data = json.loads(request.body)
    except:
        return JsonResponse({"erro": "JSON inválido"}, status=400)

    chave = data.get("chave_acesso")
    canteiro = data.get("canteiro")

    if not chave or len(chave) != 44:
        return JsonResponse({"erro": "Chave inválida"}, status=400)

    if not canteiro:
        return JsonResponse({"erro": "Canteiro é obrigatório"}, status=400)

    # Por enquanto, vamos ler o XML de teste
    xml_str = Path("exemplo.xml").read_text(encoding="utf-8")

    try:
        nf = criar_nf_a_partir_do_xml(xml_str, chave, canteiro)
    except Exception as e:
        return JsonResponse({"erro": f"Falha ao processar NF: {e}"}, status=500)

    return JsonResponse({
        "status": "ok",
        "nf_id": nf.id,
        "fornecedor": nf.nome_fantasia_fornecedor,
        "valor_total": float(nf.valor_total_nf),
        "peso_liquido": float(nf.peso_liquido),
    })
