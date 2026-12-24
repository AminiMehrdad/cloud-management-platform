package config

import (
	"testing"
)

func TestLoadRequiresDjangoURL(t *testing.T) {
	t.Setenv("GO_DJANGO_API_BASE_URL", "")
	t.Setenv("PANEL_USERNAME", "manager")
	t.Setenv("PANEL_PASSWORD", "secret")

	if _, err := Load(); err == nil {
		t.Fatal("expected error for missing django url")
	}
}

func TestLoadReadsPanelCredentials(t *testing.T) {
	t.Setenv("GO_DJANGO_API_BASE_URL", "http://localhost:8000/api/v1")
	t.Setenv("PANEL_USERNAME", "manager")
	t.Setenv("PANEL_PASSWORD", "secret")

	cfg, err := Load()
	if err != nil {
		t.Fatal(err)
	}
	if cfg.DjangoAPIBase != "http://localhost:8000/api/v1" {
		t.Fatalf("unexpected django url: %s", cfg.DjangoAPIBase)
	}
	if cfg.PanelUsername != "manager" {
		t.Fatalf("unexpected username: %s", cfg.PanelUsername)
	}
}
