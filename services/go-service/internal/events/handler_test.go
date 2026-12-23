package events

import (
	"testing"

	"cloud-management-platform/go-service/internal/status"
)

func TestHandleAppliesNewEvent(t *testing.T) {
	store := status.NewStore()
	body := []byte(`{"event_id":"e1","event_type":"service.status_changed","version":1,"service_id":125,"new_status":"suspended"}`)
	if err := HandleStatusChanged(store, body); err != nil {
		t.Fatal(err)
	}
	if store.Lookup(125) != "suspended" {
		t.Fatalf("expected suspended, got %s", store.Lookup(125))
	}
}

func TestHandleIgnoresDuplicateEvent(t *testing.T) {
	store := status.NewStore()
	body := []byte(`{"event_id":"e1","event_type":"service.status_changed","version":1,"service_id":125,"new_status":"suspended"}`)
	if err := HandleStatusChanged(store, body); err != nil {
		t.Fatal(err)
	}
	duplicate := []byte(`{"event_id":"e1","event_type":"service.status_changed","version":2,"service_id":125,"new_status":"active"}`)
	if err := HandleStatusChanged(store, duplicate); err != nil {
		t.Fatal(err)
	}
	if store.Lookup(125) != "suspended" {
		t.Fatalf("duplicate event changed status to %s", store.Lookup(125))
	}
}

func TestHandleIgnoresStaleVersion(t *testing.T) {
	store := status.NewStore()
	newer := []byte(`{"event_id":"e2","event_type":"service.status_changed","version":2,"service_id":125,"new_status":"suspended"}`)
	older := []byte(`{"event_id":"e1","event_type":"service.status_changed","version":1,"service_id":125,"new_status":"active"}`)
	if err := HandleStatusChanged(store, newer); err != nil {
		t.Fatal(err)
	}
	if err := HandleStatusChanged(store, older); err != nil {
		t.Fatal(err)
	}
	if store.Lookup(125) != "suspended" {
		t.Fatalf("stale event changed status to %s", store.Lookup(125))
	}
}

func TestHandleRejectsInvalidPayload(t *testing.T) {
	store := status.NewStore()
	if err := HandleStatusChanged(store, []byte(`{"event_id":""}`)); err == nil {
		t.Fatal("expected invalid payload error")
	}
	if store.Lookup(125) != "unknown" {
		t.Fatalf("invalid event should not update store")
	}
}
