"""
Java code generator tool for creating Spring Boot code.
"""

import os
from pathlib import Path
from typing import Dict, Any, List
from jinja2 import Template


class JavaCodeGenerator:
    """Generator for Java/Spring Boot code."""

    def __init__(self, base_path: str = "./banking-app"):
        """
        Initialize Java code generator.

        Args:
            base_path: Path to the banking application
        """
        self.base_path = Path(base_path)
        self.src_path = self.base_path / "src" / "main" / "java" / "com" / "example" / "banking"
        self.test_path = self.base_path / "src" / "test" / "java" / "com" / "example" / "banking"

    def generate_service(self, class_name: str, description: str,
                        methods: List[Dict[str, str]]) -> str:
        """
        Generate a Spring service class.

        Args:
            class_name: Name of the service class (e.g., 'AccountService')
            description: Class description
            methods: List of method specifications

        Returns:
            Generated Java code
        """
        template = Template('''package com.example.banking.service;

import com.example.banking.model.*;
import com.example.banking.repository.*;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.Optional;

/**
 * {{ description }}
 */
@Service
@RequiredArgsConstructor
public class {{ class_name }} {

    private final {{ repository_name }} {{ repository_var }};

{% for method in methods %}
    /**
     * {{ method.description }}
     */
    {% if method.readonly %}@Transactional(readOnly = true){% else %}@Transactional{% endif %}
    public {{ method.return_type }} {{ method.name }}({{ method.parameters }}) {
        // TODO: Implement {{ method.name }}
        throw new UnsupportedOperationException("Not implemented yet");
    }

{% endfor %}
}
''')

        repository_name = class_name.replace('Service', 'Repository')
        repository_var = repository_name[0].lower() + repository_name[1:]

        return template.render(
            class_name=class_name,
            description=description,
            repository_name=repository_name,
            repository_var=repository_var,
            methods=methods
        )

    def generate_controller(self, class_name: str, entity_name: str,
                           service_name: str, endpoints: List[Dict[str, str]]) -> str:
        """
        Generate a Spring REST controller.

        Args:
            class_name: Name of the controller class
            entity_name: Name of the entity
            service_name: Name of the service
            endpoints: List of endpoint specifications

        Returns:
            Generated Java code
        """
        template = Template('''package com.example.banking.controller;

import com.example.banking.model.{{ entity_name }};
import com.example.banking.service.{{ service_name }};
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for {{ entity_name }} management.
 */
@RestController
@RequestMapping("{{ base_path }}")
@RequiredArgsConstructor
public class {{ class_name }} {

    private final {{ service_name }} {{ service_var }};

{% for endpoint in endpoints %}
    @{{ endpoint.method }}{% if endpoint.path %}("{{ endpoint.path }}"){% endif %}
    public ResponseEntity<{{ endpoint.return_type }}> {{ endpoint.name }}(
        {% if endpoint.path_vars %}{{ endpoint.path_vars }}{% endif %}
        {% if endpoint.request_body %}@Valid @RequestBody {{ endpoint.request_body }}{% endif %}
    ) {
        // TODO: Implement {{ endpoint.name }}
        throw new UnsupportedOperationException("Not implemented yet");
    }

{% endfor %}
}
''')

        service_var = service_name[0].lower() + service_name[1:]
        base_path = f"/api/{entity_name.lower()}s"

        return template.render(
            class_name=class_name,
            entity_name=entity_name,
            service_name=service_name,
            service_var=service_var,
            base_path=base_path,
            endpoints=endpoints
        )

    def generate_repository(self, class_name: str, entity_name: str,
                           custom_methods: List[Dict[str, str]] = None) -> str:
        """
        Generate a Spring Data JPA repository.

        Args:
            class_name: Name of the repository interface
            entity_name: Name of the entity
            custom_methods: List of custom query methods

        Returns:
            Generated Java code
        """
        template = Template('''package com.example.banking.repository;

import com.example.banking.model.{{ entity_name }};
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

/**
 * Repository interface for {{ entity_name }} entity.
 */
@Repository
public interface {{ class_name }} extends JpaRepository<{{ entity_name }}, Long> {

{% for method in custom_methods %}
    /**
     * {{ method.description }}
     */
    {{ method.signature }};

{% endfor %}
}
''')

        return template.render(
            class_name=class_name,
            entity_name=entity_name,
            custom_methods=custom_methods or []
        )

    def write_file(self, relative_path: str, content: str, is_test: bool = False) -> str:
        """
        Write generated code to a file.

        Args:
            relative_path: Relative path from service/controller/etc directory
            content: File content
            is_test: Whether this is a test file

        Returns:
            Absolute path of created file
        """
        base = self.test_path if is_test else self.src_path
        file_path = base / relative_path

        # Create parent directories
        file_path.parent.mkdir(parents=True, exist_ok=True)

        # Write file
        file_path.write_text(content, encoding='utf-8')

        return str(file_path)

    def get_package_structure(self) -> Dict[str, Any]:
        """
        Get the current package structure of the application.

        Returns:
            Dictionary containing package information
        """
        structure = {
            "models": [],
            "repositories": [],
            "services": [],
            "controllers": []
        }

        # Scan for existing files
        for category, subdir in [
            ("models", "model"),
            ("repositories", "repository"),
            ("services", "service"),
            ("controllers", "controller")
        ]:
            path = self.src_path / subdir
            if path.exists():
                structure[category] = [
                    f.stem for f in path.glob("*.java")
                ]

        return structure
