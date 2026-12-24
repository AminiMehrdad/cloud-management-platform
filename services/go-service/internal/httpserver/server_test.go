package httpserver

import (
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"testing"

	"cloud-management-platform/go-service/internal/django"
)

type stubChecker struct {
	ready bool
}

func (s stubChecker) Ready(context.Context) bool {
	return s.ready
}

type stubReader struct {
	status string
	err    error
}

func (s stubReader) ServiceStatus(context.Context, int) (string, error) {
	return s.status, s.err
}

func TestLiveHealth(t *testing.T) {
	handler := New(stubChecker{ready: true}, stubReader{status: "active"})
	request := httptest.NewRequest(http.MethodGet, "/health/live/", nil)
	recorder := httptest.NewRecorder()

	handler.ServeHTTP(recorder, request)

	if recorder.Code != http.StatusOK {
		t.Fatalf("expected 200, got %d", recorder.Code)
	}
	assertStatus(t, recorder, "ok")
}

func TestReadyHealthUnavailable(t *testing.T) {
	handler := New(stubChecker{ready: false}, stubReader{status: "active"})
	request := httptest.NewRequest(http.MethodGet, "/health/ready/", nil)
	recorder := httptest.NewRecorder()

	handler.ServeHTTP(recorder, request)

	if recorder.Code != http.StatusServiceUnavailable {
		t.Fatalf("expected 503, got %d", recorder.Code)
	}
	assertStatus(t, recorder, "unavailable")
}

func TestHealthWithoutServiceID(t *testing.T) {
	handler := New(stubChecker{ready: true}, stubReader{status: "active"})
	request := httptest.NewRequest(http.MethodGet, "/health/", nil)
	recorder := httptest.NewRecorder()

	handler.ServeHTTP(recorder, request)

	if recorder.Code != http.StatusOK {
		t.Fatalf("expected 200, got %d", recorder.Code)
	}
	assertStatus(t, recorder, "healthy")
}

func TestHealthReturnsDjangoStatus(t *testing.T) {
	handler := New(stubChecker{ready: true}, stubReader{status: "suspended"})
	request := httptest.NewRequest(http.MethodGet, "/health/?service_id=125", nil)
	recorder := httptest.NewRecorder()

	handler.ServeHTTP(recorder, request)

	if recorder.Code != http.StatusOK {
		t.Fatalf("expected 200, got %d", recorder.Code)
	}

	var payload map[string]any
	if err := json.Unmarshal(recorder.Body.Bytes(), &payload); err != nil {
		t.Fatal(err)
	}
	if payload["status"] != "healthy" {
		t.Fatalf("unexpected status: %v", payload["status"])
	}
	if payload["service_id"] != float64(125) {
		t.Fatalf("unexpected service_id: %v", payload["service_id"])
	}
	if payload["service_status"] != "suspended" {
		t.Fatalf("unexpected service_status: %v", payload["service_status"])
	}
}

func TestHealthReturnsNotFound(t *testing.T) {
	handler := New(stubChecker{ready: true}, stubReader{err: django.ErrNotFound})
	request := httptest.NewRequest(http.MethodGet, "/health/?service_id=125", nil)
	recorder := httptest.NewRecorder()

	handler.ServeHTTP(recorder, request)

	if recorder.Code != http.StatusNotFound {
		t.Fatalf("expected 404, got %d", recorder.Code)
	}
}

func TestHealthRejectsInvalidServiceID(t *testing.T) {
	handler := New(stubChecker{ready: true}, stubReader{status: "active"})
	request := httptest.NewRequest(http.MethodGet, "/health/?service_id=abc", nil)
	recorder := httptest.NewRecorder()

	handler.ServeHTTP(recorder, request)

	if recorder.Code != http.StatusBadRequest {
		t.Fatalf("expected 400, got %d", recorder.Code)
	}
}

func TestSwaggerOriginReceivesCorsHeaders(t *testing.T) {
	handler := New(stubChecker{ready: true}, stubReader{status: "active"})
	request := httptest.NewRequest(http.MethodGet, "/health/?service_id=125", nil)
	request.Header.Set("Origin", "http://localhost:8000")
	recorder := httptest.NewRecorder()

	handler.ServeHTTP(recorder, request)

	if recorder.Code != http.StatusOK {
		t.Fatalf("expected 200, got %d", recorder.Code)
	}
	if recorder.Header().Get("Access-Control-Allow-Origin") != "http://localhost:8000" {
		t.Fatalf("missing CORS origin header: %q", recorder.Header().Get("Access-Control-Allow-Origin"))
	}
}

func TestOptionsPreflightAllowsSwaggerOrigin(t *testing.T) {
	handler := New(stubChecker{ready: true}, stubReader{status: "active"})
	request := httptest.NewRequest(http.MethodOptions, "/health/", nil)
	request.Header.Set("Origin", "http://localhost:8000")
	recorder := httptest.NewRecorder()

	handler.ServeHTTP(recorder, request)

	if recorder.Code != http.StatusNoContent {
		t.Fatalf("expected 204, got %d", recorder.Code)
	}
	if recorder.Header().Get("Access-Control-Allow-Origin") != "http://localhost:8000" {
		t.Fatalf("missing CORS origin header: %q", recorder.Header().Get("Access-Control-Allow-Origin"))
	}
}

func assertStatus(t *testing.T, recorder *httptest.ResponseRecorder, expected string) {
	t.Helper()
	var payload map[string]string
	if err := json.Unmarshal(recorder.Body.Bytes(), &payload); err != nil {
		t.Fatal(err)
	}
	if payload["status"] != expected {
		t.Fatalf("expected status %s, got %s", expected, payload["status"])
	}
}
