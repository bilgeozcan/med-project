"""Interactive setup wizard for configuring the MedCall-TR project."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Optional

import httpx
from rich.console import Console
from rich.panel import Panel

from medcall_dataset.generation.llm_client import (
    API_KEY_ENV_BY_PROVIDER,
    DEFAULT_MODELS,
    LLMClient,
)


class SetupWizard:
    """Interactive wizard to configure LLM provider and generate .env file."""

    PROVIDERS = {
        "1": ("openai", "OpenAI (reliable default)"),
        "2": ("openrouter", "OpenRouter (multi-model routing)"),
        "3": ("groq", "Groq (low-latency hosted inference)"),
        "4": ("cerebras", "Cerebras (high-speed hosted inference)"),
        "5": ("gemini", "Gemini (cost-effective hosted inference)"),
        "6": ("ollama", "Ollama (free, local, needs enough RAM)"),
    }

    def __init__(self) -> None:
        self.console = Console(legacy_windows=False)
        self.selected_provider: Optional[str] = None
        self.api_key: Optional[str] = None
        self.env_file = Path(".env")
        self.env_example = Path(".env.example")

    def run(self) -> None:
        """Run the interactive setup wizard."""
        self.console.print(
            Panel(
                "[bold cyan]Welcome to MedCall-TR![/bold cyan]",
                border_style="cyan",
            )
        )
        self.console.print()

        try:
            # Step 1: Select provider
            self._select_provider()
            if self.selected_provider is None:
                self._cancel()
                return

            # Step 2: Get API key if needed
            self._get_api_key()
            if self.api_key is None:
                self._cancel()
                return

            # Step 3: Validate API key
            if not self._validate_api_key():
                self._cancel()
                return

            # Step 4: Create .env file
            self._create_env_file()

            # Step 5: Run quick test
            self._run_quick_test()

            self.console.print()
            self.console.print(
                Panel(
                    "[bold green]Setup complete![/bold green]\n"
                    "Run [cyan]python scripts/run_api.py[/cyan] to start the API, "
                    "then start the Next.js frontend from ../web.",
                    border_style="green",
                )
            )

        except KeyboardInterrupt:
            self.console.print()
            self._cancel()

    def _select_provider(self) -> None:
        """Prompt user to select an LLM provider."""
        self.console.print("[bold]Which LLM provider do you want to use?[/bold]")
        for choice, (_, description) in self.PROVIDERS.items():
            self.console.print(f"{choice}. {description}")
        self.console.print()

        while True:
            choice = self.console.input(
                "[bold cyan]Enter choice (1-6):[/bold cyan] "
            ).strip()

            if choice in self.PROVIDERS:
                self.selected_provider, description = self.PROVIDERS[choice]
                self.console.print(f"[green]You selected: {description}[/green]")
                self.console.print()
                return
            else:
                self.console.print(
                    "[red]Invalid choice. Please enter a number from 1 to 6.[/red]"
                )

    def _get_api_key(self) -> None:
        """Prompt user for API key."""
        provider_display = API_KEY_ENV_BY_PROVIDER.get(str(self.selected_provider), "API_KEY")

        if self.selected_provider == "ollama":
            self.console.print(
                f"[bold]Enter your {provider_display}[/bold] "
                "(default: http://localhost:11434)"
            )
        else:
            self.console.print(f"[bold]Enter your {provider_display}[/bold]")

        key_input = self.console.input("[bold cyan]> [/bold cyan]").strip()

        if not key_input:
            if self.selected_provider == "ollama":
                self.api_key = "http://localhost:11434"
            else:
                self.console.print("[red]API key cannot be empty.[/red]")
                self.api_key = None
                return

        self.api_key = key_input
        self.console.print("[cyan]Testing connection...[/cyan] ", end="")

    def _validate_api_key(self) -> bool:
        """Validate the provided API key by making a test request."""
        try:
            if self.selected_provider == "gemini":
                return self._validate_gemini()
            elif self.selected_provider == "openai":
                return self._validate_openai()
            elif self.selected_provider in {"openrouter", "groq", "cerebras"}:
                return self._validate_openai_compatible(str(self.selected_provider))
            elif self.selected_provider == "ollama":
                return self._validate_ollama()
        except Exception as e:
            self.console.print()
            self.console.print(
                f"[red]Invalid {self.selected_provider.upper()} key: {str(e)[:100]}[/red]"
            )
            return False
        return False

    def _validate_gemini(self) -> bool:
        """Test Gemini API key."""
        try:
            os.environ["GEMINI_API_KEY"] = self.api_key
            client = LLMClient(model=DEFAULT_MODELS["gemini"], provider="gemini", mock=False)
            client.complete("test")
            self.console.print("[green]Valid![/green]")
            return True
        except Exception as e:
            self.console.print()
            self.console.print(
                f"[red]Invalid GEMINI key: {str(e)[:100]}. "
                "Try again or pick different provider.[/red]"
            )
            return False

    def _validate_openai(self) -> bool:
        """Test OpenAI API key."""
        try:
            os.environ["OPENAI_API_KEY"] = self.api_key
            client = LLMClient(model=DEFAULT_MODELS["openai"], provider="openai", mock=False)
            client.complete("test")
            self.console.print("[green]Valid![/green]")
            return True
        except Exception as e:
            self.console.print()
            self.console.print(
                f"[red]Invalid OPENAI key: {str(e)[:100]}. "
                "Try again or pick different provider.[/red]"
            )
            return False

    def _validate_openai_compatible(self, provider: str) -> bool:
        """Test OpenAI-compatible hosted providers."""
        try:
            env_key = API_KEY_ENV_BY_PROVIDER[provider]
            os.environ[env_key] = str(self.api_key)
            client = LLMClient(model=DEFAULT_MODELS[provider], provider=provider, mock=False)
            client.complete("Return only OK.")
            self.console.print("[green]Valid![/green]")
            return True
        except Exception as e:
            self.console.print()
            self.console.print(
                f"[red]Invalid {provider.upper()} key: {str(e)[:100]}. "
                "Try again or pick different provider.[/red]"
            )
            return False

    def _validate_ollama(self) -> bool:
        """Test Ollama connection."""
        try:
            base_url = self.api_key
            response = httpx.get(
                f"{base_url}/api/tags",
                timeout=5.0,
            )
            if response.status_code != 200:
                raise Exception(f"HTTP {response.status_code}")
            self.console.print("[green]Valid![/green]")
            return True
        except Exception as e:
            self.console.print()
            self.console.print(
                f"[red]Cannot connect to Ollama at {self.api_key}: {str(e)}. "
                "Make sure Ollama is running.[/red]"
            )
            return False

    def _create_env_file(self) -> None:
        """Create or update .env file with the selected configuration."""
        self.console.print()

        # Check if .env already exists
        if self.env_file.exists():
            overwrite = self.console.input(
                "[yellow]Found existing .env. Overwrite? (y/n):[/yellow] "
            ).strip().lower()
            if overwrite not in ("y", "yes"):
                self.console.print("[cyan]Keeping existing .env[/cyan]")
                return

        # Load existing .env if available
        env_vars = {}
        if self.env_file.exists():
            try:
                with open(self.env_file) as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#") and "=" in line:
                            key, value = line.split("=", 1)
                            env_vars[key.strip()] = value.strip()
            except Exception:
                pass

        # Update with new provider settings
        env_vars["LLM_PROVIDER"] = self.selected_provider

        if self.selected_provider in API_KEY_ENV_BY_PROVIDER and self.selected_provider != "ollama":
            env_vars[API_KEY_ENV_BY_PROVIDER[self.selected_provider]] = str(self.api_key)
            env_vars["LLM_MODEL"] = DEFAULT_MODELS.get(self.selected_provider, "")
            env_vars["MOCK_LLM"] = "false"
        elif self.selected_provider == "ollama":
            env_vars["OLLAMA_BASE_URL"] = self.api_key
            env_vars["LLM_MODEL"] = DEFAULT_MODELS["ollama"]
            env_vars["MOCK_LLM"] = "false"

        # Write .env file
        env_content = "\n".join(f"{k}={v}" for k, v in sorted(env_vars.items()))
        env_content += "\n"

        self.env_file.write_text(env_content)
        self.console.print(f"[green]✓ .env created with {self.selected_provider.upper()} settings[/green]")

    def _run_quick_test(self) -> None:
        """Run a quick test to verify the setup."""
        self.console.print()
        self.console.print(
            "[cyan]Running quick live provider test...[/cyan]"
        )

        try:
            client = LLMClient(
                model=DEFAULT_MODELS.get(str(self.selected_provider)),
                provider=str(self.selected_provider),
                mock=False,
            )
            client.complete("Return only OK.")
            self.console.print("[green]✓ Test passed![/green]")
        except Exception as e:
            self.console.print(
                f"[yellow]⚠ Test failed: {str(e)[:100]}. "
                "You can still use the CLI.[/yellow]"
            )

    def _cancel(self) -> None:
        """Cancel the setup wizard."""
        self.console.print("[yellow]Setup cancelled. Run 'medcall init' later.[/yellow]")
        sys.exit(0)


__all__ = ["SetupWizard"]
