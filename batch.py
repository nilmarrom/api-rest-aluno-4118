"""Resumo batch exportável - executar após a janela de coleta, não em cada evento."""
import json
from storage import summary

if __name__ == "__main__":
    print(json.dumps({"aluno": "aluno-4118", **summary()}, ensure_ascii=False, indent=2))
