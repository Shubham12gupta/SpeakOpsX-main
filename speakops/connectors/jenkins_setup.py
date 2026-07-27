"""
SpeakOpsX — Jenkins as Code Setup
Reads voice.config.yaml jenkins_config section
and auto-configures Jenkins credentials, jobs, plugins
"""

import os
import sys
import pathlib
import yaml
import requests
from typing import Dict, Any, Optional, List
from requests.auth import HTTPBasicAuth

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


# ═══════════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════════
def load_config(path: str = None) -> Dict:
    if path is None:
        path = str(ROOT / "voice.config.yaml")
    with open(path, "r") as f:
        return yaml.safe_load(f)


def resolve(value: str) -> str:
    if value and str(value).startswith("${") and str(value).endswith("}"):
        return os.environ.get(value[2:-1], "")
    return value or ""


def ok(operation: str, data: Any, summary: str) -> Dict:
    return {
        "success": True,
        "operation": operation,
        "data": data,
        "summary": summary,
        "error": None,
    }


def err(operation: str, error: str) -> Dict:
    return {
        "success": False,
        "operation": operation,
        "data": None,
        "summary": f"Failed: {error}",
        "error": error,
    }


# ═══════════════════════════════════════════════════════
# JENKINS SETUP ENGINE
# ═══════════════════════════════════════════════════════
class JenkinsSetup:

    def __init__(self, config: Dict = None):
        self.config = config or load_config()
        self.jenkins_cfg = self.config.get("jenkins_config", {})
        self.conn_cfg = self.config.get("connectors", {}).get("jenkins", {})

        self.url = resolve(self.conn_cfg.get("url", ""))
        self.token = resolve(self.conn_cfg.get("api_key", ""))
        self.username = resolve(self.conn_cfg.get("username", "admin"))
        self.session = None
        self.crumb = None

    # ───────────────────────────────────────────────────
    # CONNECT
    # ───────────────────────────────────────────────────
    def connect(self) -> bool:
        if not self.url:
            raise ConnectionError("Jenkins URL not set in voice.config.yaml")
        if not self.token:
            raise ConnectionError("Jenkins API token not set")

        self.session = requests.Session()
        self.session.auth = HTTPBasicAuth(self.username, self.token)
        self.crumb = self._get_crumb()
        return True

    def _get_crumb(self) -> Optional[Dict]:
        try:
            r = self.session.get(f"{self.url}/crumbIssuer/api/json", timeout=5)
            if r.status_code == 200:
                return r.json()
        except Exception:
            pass
        return None

    def _headers(self) -> Dict:
        h = {"Content-Type": "application/xml"}
        if self.crumb:
            h[self.crumb["crumbRequestField"]] = self.crumb["crumb"]
        return h

    def _json_headers(self) -> Dict:
        h = {"Content-Type": "application/json"}
        if self.crumb:
            h[self.crumb["crumbRequestField"]] = self.crumb["crumb"]
        return h

    # ═══════════════════════════════════════════════════
    # SETUP ALL
    # ═══════════════════════════════════════════════════
    def setup_all(self) -> Dict:
        results = {"credentials": [], "jobs": [], "plugins": [], "errors": []}
        print("\n🔧  SpeakOpsX — Jenkins Setup\n")

        # credentials
        for cred in self.jenkins_cfg.get("credentials", []):
            r = self.create_credential(cred)
            if r["success"]:
                print(f"  ✅  credential: {cred['id']}")
                results["credentials"].append({"id": cred["id"], "status": "created"})
            else:
                print(f"  ❌  credential: {cred['id']} — {r['error']}")
                results["errors"].append(r["error"])

        # plugins
        plugins = self.jenkins_cfg.get("plugins", [])
        if plugins:
            r = self.install_plugins(plugins)
            if r["success"]:
                print(f"  ✅  plugins: {len(plugins)} queued")
                results["plugins"] = plugins
            else:
                results["errors"].append(r["error"])

        # jobs
        for job in self.jenkins_cfg.get("jobs", []):
            r = self.create_job(job)
            if r["success"]:
                print(f"  ✅  job: {job['name']}")
                results["jobs"].append({"name": job["name"], "status": "created"})
            else:
                print(f"  ❌  job: {job['name']} — {r['error']}")
                results["errors"].append(r["error"])

        total = len(results["credentials"]) + len(results["jobs"])
        errors = len(results["errors"])
        summary = f"Setup complete — {total} items configured"
        if errors:
            summary += f", {errors} errors"

        print(f"\n{'✅' if not errors else '⚠️'}  {summary}\n")
        return ok("setup_all", results, summary)

    # ═══════════════════════════════════════════════════
    # CREDENTIALS
    # ═══════════════════════════════════════════════════
    def create_credential(self, cred: Dict) -> Dict:
        cred_id = cred.get("id", "")
        xml = self._build_credential_xml(cred)
        if not xml:
            return err("create_credential", f"Unsupported type: {cred.get('type')}")

        check = self.session.get(
            f"{self.url}/credentials/store/system/domain/_/credential/{cred_id}/api/json",
            timeout=5,
        )

        if check.status_code == 200:
            r = self.session.post(
                f"{self.url}/credentials/store/system/domain/_/credential/{cred_id}/config.xml",
                data=xml,
                headers=self._headers(),
                timeout=10,
            )
        else:
            r = self.session.post(
                f"{self.url}/credentials/store/system/domain/_/createCredentials",
                data=xml,
                headers=self._headers(),
                timeout=10,
            )

        if r.status_code in [200, 201, 302]:
            return ok(
                "create_credential",
                {"id": cred_id},
                f"Credential '{cred_id}' configured",
            )
        return err("create_credential", f"Jenkins returned {r.status_code}")

    def _build_credential_xml(self, cred: Dict) -> Optional[str]:
        cred_type = cred.get("type", "secret_text")
        cred_id = cred.get("id", "")
        description = cred.get("description", "")

        if cred_type == "secret_text":
            value = resolve(cred.get("value", ""))
            return f"""<org.jenkinsci.plugins.plaincredentials.impl.StringCredentialsImpl>
  <scope>GLOBAL</scope><id>{cred_id}</id>
  <description>{description}</description>
  <secret>{value}</secret>
</org.jenkinsci.plugins.plaincredentials.impl.StringCredentialsImpl>"""

        elif cred_type == "username_password":
            username = resolve(cred.get("username", ""))
            password = resolve(cred.get("password", ""))
            return f"""<com.cloudbees.plugins.credentials.impl.UsernamePasswordCredentialsImpl>
  <scope>GLOBAL</scope><id>{cred_id}</id>
  <description>{description}</description>
  <username>{username}</username>
  <password>{password}</password>
</com.cloudbees.plugins.credentials.impl.UsernamePasswordCredentialsImpl>"""

        elif cred_type == "secret_file":
            file_path = cred.get("file_path", "")
            if not pathlib.Path(file_path).exists():
                return None
            import base64

            with open(file_path, "rb") as f:
                content = base64.b64encode(f.read()).decode()
            filename = pathlib.Path(file_path).name
            return f"""<org.jenkinsci.plugins.plaincredentials.impl.FileCredentialsImpl>
  <scope>GLOBAL</scope><id>{cred_id}</id>
  <description>{description}</description>
  <fileName>{filename}</fileName>
  <secretBytes>{content}</secretBytes>
</org.jenkinsci.plugins.plaincredentials.impl.FileCredentialsImpl>"""

        return None

    # ═══════════════════════════════════════════════════
    # JOBS
    # ═══════════════════════════════════════════════════
    def create_job(self, job: Dict) -> Dict:
        job_name = job.get("name", "")
        if not job_name:
            return err("create_job", "Job name required")

        xml = self._build_job_xml(job)
        check = self.session.get(f"{self.url}/job/{job_name}/api/json", timeout=5)

        if check.status_code == 200:
            r = self.session.post(
                f"{self.url}/job/{job_name}/config.xml",
                data=xml,
                headers=self._headers(),
                timeout=10,
            )
            action = "updated"
        else:
            r = self.session.post(
                f"{self.url}/createItem?name={job_name}",
                data=xml,
                headers=self._headers(),
                timeout=10,
            )
            action = "created"

        if r.status_code in [200, 201, 302]:
            return ok(
                "create_job",
                {"name": job_name, "action": action},
                f"Job '{job_name}' {action}",
            )
        return err("create_job", f"Jenkins returned {r.status_code}: {r.text[:100]}")

    def _build_job_xml(self, job: Dict) -> str:
        description = job.get("description", "")
        pipeline_script = job.get("pipeline_script", "")
        parameters = job.get("parameters", [])
        triggers = job.get("triggers", {})

        params_xml = ""
        if parameters:
            items = []
            for p in parameters:
                pn = p.get("name", "")
                pd = p.get("description", "")
                pv = p.get("default", "")
                pt = p.get("type", "string")

                if pt == "string":
                    items.append(f"""<hudson.model.StringParameterDefinition>
          <name>{pn}</name><description>{pd}</description><defaultValue>{pv}</defaultValue>
        </hudson.model.StringParameterDefinition>""")
                elif pt == "choice":
                    choices = "".join(
                        f"<string>{c}</string>" for c in p.get("choices", [])
                    )
                    items.append(f"""<hudson.model.ChoiceParameterDefinition>
          <name>{pn}</name><description>{pd}</description>
          <choices>{choices}</choices>
        </hudson.model.ChoiceParameterDefinition>""")
                elif pt == "boolean":
                    items.append(f"""<hudson.model.BooleanParameterDefinition>
          <name>{pn}</name><description>{pd}</description><defaultValue>{pv}</defaultValue>
        </hudson.model.BooleanParameterDefinition>""")

            params_xml = f"<hudson.model.ParametersDefinitionProperty><parameterDefinitions>{''.join(items)}</parameterDefinitions></hudson.model.ParametersDefinitionProperty>"

        triggers_xml = ""
        trigger_items = []
        if triggers.get("cron"):
            trigger_items.append(
                f"<hudson.triggers.TimerTrigger><spec>{triggers['cron']}</spec></hudson.triggers.TimerTrigger>"
            )
        if triggers.get("github_push"):
            trigger_items.append(
                "<com.cloudbees.jenkins.GitHubPushTrigger><spec></spec></com.cloudbees.jenkins.GitHubPushTrigger>"
            )
        if triggers.get("poll_scm"):
            trigger_items.append(
                f"<hudson.triggers.SCMTrigger><spec>{triggers['poll_scm']}</spec></hudson.triggers.SCMTrigger>"
            )
        if trigger_items:
            triggers_xml = f"<triggers>{''.join(trigger_items)}</triggers>"

        return f"""<?xml version='1.1' encoding='UTF-8'?>
<flow-definition plugin="workflow-job">
  <description>{description}</description>
  <keepDependencies>false</keepDependencies>
  <properties>{params_xml}</properties>
  {triggers_xml}
  <definition class="org.jenkinsci.plugins.workflow.cps.CpsFlowDefinition" plugin="workflow-cps">
    <script>{pipeline_script}</script>
    <sandbox>true</sandbox>
  </definition>
  <disabled>false</disabled>
</flow-definition>"""

    # ═══════════════════════════════════════════════════
    # PLUGINS
    # ═══════════════════════════════════════════════════
    def install_plugins(self, plugins: List[str]) -> Dict:
        xml = "".join(f'<install plugin="{p}@latest" />' for p in plugins)
        body = f"<jenkins>{xml}</jenkins>"
        r = self.session.post(
            f"{self.url}/pluginManager/installNecessaryPlugins",
            data=body,
            headers=self._headers(),
            timeout=30,
        )
        if r.status_code in [200, 302]:
            return ok(
                "install_plugins",
                {"plugins": plugins},
                f"{len(plugins)} plugins queued",
            )
        return err("install_plugins", f"Jenkins returned {r.status_code}")

    # ═══════════════════════════════════════════════════
    # VALIDATE CONFIG
    # ═══════════════════════════════════════════════════
    def validate_config(self) -> Dict:
        errors = []
        warnings = []
        jc = self.config.get("jenkins_config", {})

        if not jc:
            return err(
                "validate_config", "jenkins_config section missing in voice.config.yaml"
            )

        for cred in jc.get("credentials", []):
            if not cred.get("id"):
                errors.append("Credential missing 'id'")
            valid_types = ["secret_text", "username_password", "secret_file", "ssh_key"]
            if cred.get("type") not in valid_types:
                errors.append(f"Invalid credential type: {cred.get('type')}")
            for field in ["value", "username", "password"]:
                val = cred.get(field, "")
                if val and str(val).startswith("${"):
                    var_name = val[2:-1]
                    if not os.environ.get(var_name):
                        warnings.append(f"Env var {val} not set for '{cred.get('id')}'")

        for job in jc.get("jobs", []):
            if not job.get("name"):
                errors.append("Job missing 'name'")
            if not job.get("pipeline_script"):
                warnings.append(f"Job '{job.get('name')}' has no pipeline_script")

        if errors:
            return err("validate_config", " | ".join(errors))

        summary = "Config valid"
        if warnings:
            summary += f" — {len(warnings)} warnings"
        return ok("validate_config", {"warnings": warnings}, summary)

    # ═══════════════════════════════════════════════════
    # LIST JOBS
    # ═══════════════════════════════════════════════════
    def list_jobs(self) -> Dict:
        r = self.session.get(
            f"{self.url}/api/json?tree=jobs[name,color,lastBuild[result]]", timeout=10
        )
        if r.status_code != 200:
            return err("list_jobs", f"Jenkins returned {r.status_code}")
        jobs = r.json().get("jobs", [])
        return ok("list_jobs", {"jobs": jobs}, f"{len(jobs)} jobs found")


# ═══════════════════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════════════════
if __name__ == "__main__":
    print("\n🔧  SpeakOpsX — Jenkins Setup Tool\n")
    setup = JenkinsSetup()

    val = setup.validate_config()
    if not val["success"]:
        print(f"❌  Config error: {val['error']}")
        sys.exit(1)

    print(f"✅  Config valid — {val['summary']}\n")

    try:
        setup.connect()
        print("✅  Connected to Jenkins\n")
        result = setup.setup_all()
        if not result["success"]:
            print(f"❌  {result['error']}")
    except ConnectionError as e:
        print(f"❌  {e}")
        print("    Set JENKINS_URL and JENKINS_TOKEN env vars")
