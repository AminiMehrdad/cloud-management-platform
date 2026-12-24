package django

import (
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"
)

func TestServiceStatusReadsDjango(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		switch {
		case r.URL.Path == "/api/v1/auth/login/":
			if r.Header.Get("X-Token-Delivery") != "body" {
				t.Fatalf("missing token delivery header")
			}
			_ = json.NewEncoder(w).Encode(map[string]string{"access_token": "token-1"})
		case r.URL.Path == "/api/v1/services/5/":
			if r.Header.Get("Authorization") != "Bearer token-1" {
				t.Fatalf("missing bearer token")
			}
			_ = json.NewEncoder(w).Encode(map[string]string{"status": "suspended"})
		default:
			http.NotFound(w, r)
		}
	}))
	defer server.Close()

	client, err := NewClient(server.URL+"/api/v1", "manager", "secret", time.Second)
	if err != nil {
		t.Fatal(err)
	}

	status, err := client.ServiceStatus(context.Background(), 5)
	if err != nil {
		t.Fatal(err)
	}
	if status != "suspended" {
		t.Fatalf("unexpected status: %s", status)
	}
}

func TestServiceStatusMissingService(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/api/v1/auth/login/" {
			_ = json.NewEncoder(w).Encode(map[string]string{"access_token": "token-1"})
			return
		}
		http.NotFound(w, r)
	}))
	defer server.Close()

	client, err := NewClient(server.URL+"/api/v1", "manager", "secret", time.Second)
	if err != nil {
		t.Fatal(err)
	}

	_, err = client.ServiceStatus(context.Background(), 99)
	if !errors.Is(err, ErrNotFound) {
		t.Fatalf("expected not found, got %v", err)
	}
}

func TestReadyChecksDjangoHealth(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/health/live/" {
			http.NotFound(w, r)
			return
		}
		w.WriteHeader(http.StatusOK)
	}))
	defer server.Close()

	client, err := NewClient(server.URL+"/api/v1", "manager", "secret", time.Second)
	if err != nil {
		t.Fatal(err)
	}
	if !client.Ready(context.Background()) {
		t.Fatal("expected django health to be ready")
	}
}
