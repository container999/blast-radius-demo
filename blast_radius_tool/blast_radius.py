# blast_radius.py
"""
Blast Radius Prediction Tool for Kubernetes Manifests

- Parses Kubernetes manifests (YAML)
- Maps resource dependencies
- Predicts blast radius for changes
- Outputs Markdown report and Mermaid.js graph
"""

import sys
import os
import yaml
from typing import List, Dict, Any

class BlastRadiusAnalyzer:
    def __init__(self, manifest_paths: List[str]):
        self.manifest_paths = manifest_paths
        self.resources = []
        self.dependency_graph = {}

    def load_manifests(self):
        for path in self.manifest_paths:
            with open(path, 'r') as f:
                docs = list(yaml.safe_load_all(f))
                self.resources.extend(docs)

    def build_dependency_graph(self):
        # Simple dependency mapping: Services -> Deployments, ConfigMaps/Secrets -> Pods, etc.
        for res in self.resources:
            kind = res.get('kind')
            metadata = res.get('metadata', {})
            name = metadata.get('name')
            if not kind or not name:
                continue
            self.dependency_graph.setdefault(name, set())
            if kind == 'Deployment':
                # Check for ConfigMap/Secret usage
                spec = res.get('spec', {})
                template = spec.get('template', {})
                containers = template.get('spec', {}).get('containers', [])
                for c in containers:
                    env = c.get('env', [])
                    for e in env:
                        value_from = e.get('valueFrom', {})
                        if 'configMapKeyRef' in value_from:
                            cm = value_from['configMapKeyRef'].get('name')
                            if cm:
                                self.dependency_graph[name].add(cm)
                        if 'secretKeyRef' in value_from:
                            sec = value_from['secretKeyRef'].get('name')
                            if sec:
                                self.dependency_graph[name].add(sec)
            if kind == 'Service':
                # Link Service to Deployment by selector
                spec = res.get('spec', {})
                selector = spec.get('selector', {})
                for dep in self.resources:
                    if dep.get('kind') == 'Deployment':
                        dep_labels = dep.get('spec', {}).get('template', {}).get('metadata', {}).get('labels', {})
                        if all(item in dep_labels.items() for item in selector.items()):
                            self.dependency_graph[name].add(dep.get('metadata', {}).get('name'))

    def generate_mermaid_graph(self) -> str:
        lines = ["graph TD"]
        for src, targets in self.dependency_graph.items():
            for tgt in targets:
                lines.append(f"    {src} --> {tgt}")
        return "\n".join(lines)

    def generate_report(self) -> str:
        report = "## Blast Radius Report\n\n"
        report += f"**Resources analyzed:** {len(self.resources)}\n\n"
        report += "### Dependency Graph (Mermaid.js)\n"
        report += "```mermaid\n" + self.generate_mermaid_graph() + "\n```\n"
        report += "\n### Affected Resources\n"
        for name, deps in self.dependency_graph.items():
            if deps:
                report += f"- **{name}** affects: {', '.join(deps)}\n"
        return report

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python blast_radius.py <manifest1.yaml> [<manifest2.yaml> ...]")
        sys.exit(1)
    analyzer = BlastRadiusAnalyzer(sys.argv[1:])
    analyzer.load_manifests()
    analyzer.build_dependency_graph()
    print(analyzer.generate_report())
