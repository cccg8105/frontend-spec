import contextlib
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI_DIR = Path(__file__).resolve().parent.parent
CLI_MAIN = CLI_DIR / "main.py"
if str(CLI_DIR) not in sys.path:
    sys.path.insert(0, str(CLI_DIR))

from frontend_spec.commands.check_cmd import run_check
from frontend_spec.commands.init_cmd import run_init
from frontend_spec.commands.new_req_cmd import run_new_req
from frontend_spec.commands.resolve_cmd import run_resolve
from frontend_spec.validator.schema_validator import (
    extract_requirement_data,
    load_json_schema,
    validate_against_schema,
)


def _create_valid_uf(uf_path: Path, uf_id: str, domain: str = "auth") -> None:
    uf_path.parent.mkdir(parents=True, exist_ok=True)
    uf_path.write_text(
        f"""---
id: {uf_id}
title: "Flujo validado"
domain: "{domain}"
actor: "Usuario Final"
route: "/{domain}"
status: "Activo"
auth_required: false
fsm_required: false
viewports:
  - mobile
  - desktop
---

# {uf_id}: Flujo validado

## 2. Diagrama del Flujo de Interaccion (Mermaid)
```mermaid
flowchart TD
    A --> B
```

## 4. Matriz de Estados de Interfaz y Casos Borde

| Estado UI | Condicion de Disparo | Que ve el usuario | Accion / Recuperacion |
| :--- | :--- | :--- | :--- |
| **Loading** | Carga inicial | Skeleton | Esperar |

## 6. Accesibilidad (WCAG 2.1 AA) y Responsive
- **Foco Inicial y Teclado:** Foco inicial en titulo principal.
- **Roles Semánticos:** Uso de main y heading.
- **Responsive:** Sin desbordamiento horizontal en 390px.
""",
        encoding="utf-8",
    )


class TestChangeSpecAndLivingDocs(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_extract_requirement_data_change_spec_and_schema(self):
        block_with_cs = """
### [REQ-UI-AUTH-001] Login accesible
- **Prioridad:** P1
- **Tipo:** Feature (MINOR)
- **Versión Objetivo:** `v0.2.0`
- **Referencia Funcional:** `docs/functional/user-flows/UF-AUTH-001-login.md`
- **Referencia Técnica:** `docs/design/tokens-and-themes.md`
- **Detalle de Cambio:** `docs/backlog/changes/REQ-UI-AUTH-001.md`

#### Fronteras y Artefactos:
- **Artefactos a Modificar / Crear:**
  - `src/features/auth/Login.tsx` [NEW]
- **Restricciones:**
  - Ninguna

#### Criterios de Aceptación:
- [ ] Completar login accesible
"""
        data = extract_requirement_data(block_with_cs)
        self.assertEqual(
            data["references"]["change_spec"],
            "docs/backlog/changes/REQ-UI-AUTH-001.md",
        )
        schema = load_json_schema("requirement.schema.json")
        self.assertIsNotNone(schema)
        self.assertEqual(validate_against_schema(data, schema), [])

        block_na = block_with_cs.replace(
            "`docs/backlog/changes/REQ-UI-AUTH-001.md`", "`N/A (PATCH)`"
        )
        self.assertEqual(extract_requirement_data(block_na)["references"]["change_spec"], "")

        block_missing = block_with_cs.replace(
            "- **Detalle de Cambio:** `docs/backlog/changes/REQ-UI-AUTH-001.md`\n", ""
        )
        data_missing = extract_requirement_data(block_missing)
        self.assertEqual(data_missing["references"]["change_spec"], "")
        self.assertEqual(validate_against_schema(data_missing, schema), [])

    def test_strict_change_spec_enforcement_links_and_non_overwrite(self):
        proj = self.tmp / "app-three-layer"
        run_init(proj, harness="antigravity")
        self.assertTrue((proj / ".spec" / "templates" / "_template_change_spec.md").is_file())

        uf_path = proj / "docs" / "functional" / "user-flows" / "UF-AUTH-001-login.md"
        _create_valid_uf(uf_path, "UF-AUTH-001", domain="auth")

        # 1. MINOR sin --with-change-spec falla en run_check (Opcion B Estricta)
        req_no_cs = run_new_req(
            proj,
            title="Login sin change spec",
            domain="auth",
            impact="MINOR",
            uf_ref="docs/functional/user-flows/UF-AUTH-001-login.md",
            with_change_spec=False,
        )
        self.assertEqual(req_no_cs, "REQ-UI-AUTH-001")
        self.assertFalse(run_check(proj))

        # 2. Pre-crear un archivo change spec manual y verificar que --with-change-spec no lo sobrescribe
        req2_id = "REQ-UI-AUTH-002"
        custom_cs = proj / "docs" / "backlog" / "changes" / f"{req2_id}.md"
        custom_cs.parent.mkdir(parents=True, exist_ok=True)
        custom_body = (
            "---\nid: CHG-REQ-UI-AUTH-002\n---\n\n"
            "# Custom Change Spec\n\n"
            "Ver [UF-AUTH-001](../../functional/user-flows/UF-AUTH-001-login.md)\n"
        )
        custom_cs.write_text(custom_body, encoding="utf-8")

        # Limpiar REQ-UI-AUTH-001 antes y registrar REQ-UI-AUTH-001 desde CLI con --with-change-spec
        run_init(proj, harness="antigravity", force=True)
        _create_valid_uf(uf_path, "UF-AUTH-001", domain="auth")
        custom_cs_001 = proj / "docs" / "backlog" / "changes" / "REQ-UI-AUTH-001.md"
        custom_cs_001.parent.mkdir(parents=True, exist_ok=True)
        custom_cs_001.write_text(custom_body, encoding="utf-8")

        proc = subprocess.run(
            [
                sys.executable,
                str(CLI_MAIN),
                "req:new",
                "Login con change spec",
                "--domain",
                "auth",
                "--impact",
                "MINOR",
                "--uf",
                "docs/functional/user-flows/UF-AUTH-001-login.md",
                "--with-change-spec",
                "--dir",
                str(proj),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(custom_cs_001.read_text(encoding="utf-8"), custom_body)
        self.assertTrue(run_check(proj))

        # 3. Enlace roto dentro de docs/backlog/changes/REQ-UI-AUTH-001.md debe fallar check
        custom_cs_001.write_text(
            custom_body + "\n- [Roto](./fantasma.md)\n", encoding="utf-8"
        )
        self.assertFalse(run_check(proj))

        # 4. Archivo Detalle de Cambio eliminado del disco debe fallar check
        custom_cs_001.unlink()
        self.assertFalse(run_check(proj))

        # 5. MAJOR generado con --with-change-spec desde template canonico pasa check
        req_major = run_new_req(
            proj,
            title="Nuevo checkout accesible",
            domain="billing",
            impact="MAJOR",
            uf_ref="docs/functional/user-flows/UF-AUTH-001-login.md",
            with_change_spec=True,
        )
        self.assertEqual(req_major, "REQ-UI-BILLING-001")
        major_cs = proj / "docs" / "backlog" / "changes" / "REQ-UI-BILLING-001.md"
        self.assertTrue(major_cs.is_file())
        major_cs_text = major_cs.read_text(encoding="utf-8")
        self.assertIn("CHG-REQ-UI-BILLING-001", major_cs_text)
        self.assertIn("## 2. Impacto en Documentos Vivos (Delta)", major_cs_text)
        # Restaurar custom_cs_001 limpio para verificar todo el proyecto
        custom_cs_001.write_text(custom_body, encoding="utf-8")
        self.assertTrue(run_check(proj, strict_backlog=True))

    def test_patch_preserves_uf_ref_and_resolve_prints_dual_checklist(self):
        proj = self.tmp / "patch-enrich"
        run_init(proj, harness="antigravity")

        uf_path = proj / "docs" / "functional" / "user-flows" / "UF-CORE-001-search.md"
        _create_valid_uf(uf_path, "UF-CORE-001", domain="core")

        req_patch = run_new_req(
            proj,
            title="Fix estado vacio y foco en buscador",
            domain="core",
            impact="PATCH",
            uf_ref="docs/functional/user-flows/UF-CORE-001-search.md",
            with_change_spec=True,
        )
        self.assertEqual(req_patch, "REQ-UI-CORE-001")

        pending_text = (proj / "docs" / "backlog" / "pending.md").read_text(encoding="utf-8")
        self.assertIn(
            "- **Referencia Funcional:** `docs/functional/user-flows/UF-CORE-001-search.md`",
            pending_text,
        )
        self.assertIn(
            "- **Detalle de Cambio:** `docs/backlog/changes/REQ-UI-CORE-001.md`",
            pending_text,
        )
        self.assertTrue(run_check(proj, strict_backlog=True))

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            ok = run_resolve(proj, "REQ-UI-CORE-001", auto_bump=False)
        self.assertTrue(ok)

        out = buf.getvalue()
        self.assertIn(
            "Checklist Pre-Resolve (Documentos Vivos Funcionales a confirmar/enriquecer)",
            out,
        )
        self.assertIn("UF-CORE-001-search.md", out)
        self.assertIn(
            "Checklist Pre-Resolve (Referencias Tecnicas a confirmar/actualizar)",
            out,
        )

        changelog_text = (proj / "docs" / "backlog" / "changelog.md").read_text(encoding="utf-8")
        self.assertIn(
            "- **Detalle de Cambio:** `docs/backlog/changes/REQ-UI-CORE-001.md`",
            changelog_text,
        )


if __name__ == "__main__":
    unittest.main()
