package events

import (
	"encoding/json"
	"fmt"
	"strings"

	"cloud-management-platform/go-service/internal/status"
)

type StatusChanged struct {
	EventID   string `json:"event_id"`
	EventType string `json:"event_type"`
	Version   int    `json:"version"`
	ServiceID int    `json:"service_id"`
	NewStatus string `json:"new_status"`
}

func HandleStatusChanged(store *status.Store, body []byte) error {
	var event StatusChanged
	if err := json.Unmarshal(body, &event); err != nil {
		return fmt.Errorf("invalid json")
	}
	if strings.TrimSpace(event.EventID) == "" || event.Version < 1 || event.ServiceID <= 0 {
		return fmt.Errorf("invalid event")
	}
	if event.EventType != "" && event.EventType != "service.status_changed" {
		return fmt.Errorf("unsupported event")
	}
	if event.NewStatus != "active" && event.NewStatus != "suspended" {
		return fmt.Errorf("invalid status")
	}
	store.Apply(event.ServiceID, event.EventID, event.Version, event.NewStatus)
	return nil
}
