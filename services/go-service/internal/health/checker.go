package health

import (
	"context"
	"net"
	"time"

	"cloud-management-platform/go-service/internal/config"
)

type Checker interface {
	Ready(ctx context.Context) bool
}

type RabbitMQChecker struct {
	Address string
	Timeout time.Duration
}

func NewRabbitMQChecker(rabbitURL string, timeout time.Duration) *RabbitMQChecker {
	address, err := config.RabbitMQAddress(rabbitURL)
	if err != nil {
		address = ""
	}
	return &RabbitMQChecker{Address: address, Timeout: timeout}
}

func (c *RabbitMQChecker) Ready(ctx context.Context) bool {
	if c == nil || c.Address == "" {
		return false
	}
	dialer := net.Dialer{Timeout: c.Timeout}
	conn, err := dialer.DialContext(ctx, "tcp", c.Address)
	if err != nil {
		return false
	}
	_ = conn.Close()
	return true
}
