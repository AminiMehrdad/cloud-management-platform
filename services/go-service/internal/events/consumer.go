package events

import (
	"context"
	"fmt"
	"log/slog"
	"time"

	amqp "github.com/rabbitmq/amqp091-go"

	"cloud-management-platform/go-service/internal/status"
)

type Topology struct {
	Exchange   string
	Queue      string
	RoutingKey string
	DLX        string
	DLQ        string
}

func DefaultTopology() Topology {
	return Topology{
		Exchange:   "services.events",
		Queue:      "service.status_changed",
		RoutingKey: "service.status_changed",
		DLX:        "services.events.dlx",
		DLQ:        "service.status_changed.dlq",
	}
}

type Consumer struct {
	url      string
	store    *status.Store
	topology Topology
	logger   *slog.Logger
}

func NewConsumer(url string, store *status.Store, logger *slog.Logger) *Consumer {
	return &Consumer{
		url:      url,
		store:    store,
		topology: DefaultTopology(),
		logger:   logger,
	}
}

func (c *Consumer) Run(ctx context.Context) {
	for {
		if ctx.Err() != nil {
			return
		}
		if err := c.consumeOnce(ctx); err != nil && ctx.Err() == nil {
			c.logger.Error("rabbitmq consumer disconnected", "error", err.Error())
		}
		select {
		case <-ctx.Done():
			return
		case <-time.After(2 * time.Second):
		}
	}
}

func (c *Consumer) consumeOnce(ctx context.Context) error {
	if c.url == "" {
		return fmt.Errorf("rabbitmq url is empty")
	}
	conn, err := amqp.Dial(c.url)
	if err != nil {
		return err
	}
	defer conn.Close()

	ch, err := conn.Channel()
	if err != nil {
		return err
	}
	defer ch.Close()

	if err := declareTopology(ch, c.topology); err != nil {
		return err
	}
	if err := ch.Qos(1, 0, false); err != nil {
		return err
	}

	deliveries, err := ch.Consume(c.topology.Queue, "", false, false, false, false, nil)
	if err != nil {
		return err
	}

	connClose := conn.NotifyClose(make(chan *amqp.Error, 1))
	chClose := ch.NotifyClose(make(chan *amqp.Error, 1))

	for {
		select {
		case <-ctx.Done():
			return nil
		case err := <-connClose:
			if err != nil {
				return err
			}
			return fmt.Errorf("rabbitmq connection closed")
		case err := <-chClose:
			if err != nil {
				return err
			}
			return fmt.Errorf("rabbitmq channel closed")
		case delivery, ok := <-deliveries:
			if !ok {
				return fmt.Errorf("rabbitmq delivery channel closed")
			}
			if err := HandleStatusChanged(c.store, delivery.Body); err != nil {
				c.logger.Error("invalid status event", "error", err.Error())
				_ = delivery.Nack(false, false)
				continue
			}
			_ = delivery.Ack(false)
		}
	}
}

func declareTopology(ch *amqp.Channel, topology Topology) error {
	if err := ch.ExchangeDeclare(topology.Exchange, "direct", true, false, false, false, nil); err != nil {
		return err
	}
	if err := ch.ExchangeDeclare(topology.DLX, "direct", true, false, false, false, nil); err != nil {
		return err
	}
	if _, err := ch.QueueDeclare(topology.DLQ, true, false, false, false, nil); err != nil {
		return err
	}
	if err := ch.QueueBind(topology.DLQ, topology.RoutingKey, topology.DLX, false, nil); err != nil {
		return err
	}
	if _, err := ch.QueueDeclare(topology.Queue, true, false, false, false, amqp.Table{
		"x-dead-letter-exchange":    topology.DLX,
		"x-dead-letter-routing-key": topology.RoutingKey,
	}); err != nil {
		return err
	}
	return ch.QueueBind(topology.Queue, topology.RoutingKey, topology.Exchange, false, nil)
}
