package config

import "testing"

func TestRabbitMQAddress(t *testing.T) {
	address, err := RabbitMQAddress("amqp://guest:guest@localhost:5672/")
	if err != nil {
		t.Fatal(err)
	}
	if address != "localhost:5672" {
		t.Fatalf("unexpected address: %s", address)
	}
}

func TestRabbitMQAddressRejectsEmptyURL(t *testing.T) {
	if _, err := RabbitMQAddress(""); err == nil {
		t.Fatal("expected error for empty url")
	}
}
