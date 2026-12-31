using Confluent.Kafka;
using Parchwell.Kafka.Authentication;
using Parchwell.Kafka.Statistics;
using Parchwell.LoadGen.Common.Monitoring;

namespace Parchwell.LoadGen.SingleActionV2;

internal sealed class ProbeV2SessionFactory
{
    private readonly Func<IReadOnlyDictionary<string, string>, ProbeV2Capture, CancellationToken, IProducer<byte[], byte[]>> producer;
    private readonly Func<IReadOnlyDictionary<string, string>, ProbeV2Capture, CancellationToken, (IConsumer<byte[], byte[]> Client, KafkaOAuthBearerSession Authentication)> consumer;
    private readonly Func<IClient, string, TimeSpan, int[]> metadata;
    private readonly Func<IClient, IAdminClient> admin;
    private readonly Func<IReadOnlyDictionary<string, string>, Action<LogMessage>, CancellationToken, IDisposable> offerClient;
    private readonly Func<IReadOnlyDictionary<string, string>, CancellationToken, IProducer<byte[], byte[]>> controlClient;
    private readonly Func<Func<ProjectedTokenFileObservation>> createProjectedFileSampler;
    private readonly bool testHandlerRefreshPath;
    internal ProbeV2SessionFactory(KafkaAuthenticationFactory authentication, ProbeV2Options options, NativeMonitoringHost? monitoring = null,
        Func<ProducerBuilder<byte[], byte[]>, IProducer<byte[], byte[]>>? buildProducer = null,
        Func<ConsumerBuilder<byte[], byte[]>, IConsumer<byte[], byte[]>>? buildConsumer = null)
    {
        buildProducer ??= builder => builder.Build();
        buildConsumer ??= builder => builder.Build();
        testHandlerRefreshPath = options.TestHandlerRefreshPath;
        ProbeV2Stage stage = ProbeV2Stage.For(options.ScenarioId, options.ConfigurationId, options.Stage);
        producer = (settings, capture, cancellation) =>
        {
            KafkaNativeMonitoringLifetime? lifetime = monitoring?.Begin(new(options.ScenarioId, options.RunId, stage.Role, settings["client.id"]));
            Action<string> statistics = NativeMonitoringCallback.CreateSelective(capture.TryStatistics, monitoring, lifetime, capture.MaxStatisticsReportBytes);
            try
            {
            if (options.NativeAuthentication.Length != 0)
            {
                IProducer<byte[], byte[]> native = buildProducer(new ProducerBuilder<byte[], byte[]>(new ProducerConfig(settings.ToDictionary(pair => pair.Key, pair => pair.Value, StringComparer.Ordinal)))
                    .SetLogHandler((_, value) => capture.Log(value)).SetErrorHandler((_, value) => capture.Error(value))
                    .SetStatisticsHandler((_, value) => statistics(value)));
                lifetime?.MarkBuilt();
                return native;
            }
            var identity = new KafkaAuthenticationIdentity(options.ScenarioId, options.RunId, stage.Role, settings["client.id"]);
            KafkaOAuthBearerSession session = options.TestHandlerRefreshPath
                ? authentication.CreateRefreshPathTestSession(identity, 5000, cancellation)
                : capture.CaptureAuthenticationMetadata
                    ? authentication.CreateObservedSession(identity, cancellation)
                    : authentication.CreateSession(identity, cancellation);
            capture.AttachAuthentication(session);
            IProducer<byte[], byte[]> client = buildProducer(authentication.CreateProducerBuilder<byte[], byte[]>(new ProducerConfig(settings.ToDictionary(pair => pair.Key, pair => pair.Value, StringComparer.Ordinal)), session)
                .SetLogHandler((_, value) => capture.Log(value)).SetErrorHandler((_, value) => capture.Error(value))
                .SetStatisticsHandler((_, value) => statistics(value)));
            lifetime?.MarkBuilt();
            return client;
            }
            catch { lifetime?.MarkBuildFailed(); throw; }
        };
        consumer = (settings, capture, cancellation) =>
        {
            KafkaNativeMonitoringLifetime? lifetime = monitoring?.Begin(new(options.ScenarioId, options.RunId, stage.Role, settings["client.id"]));
            Action<string> statistics = NativeMonitoringCallback.CreateSelective(capture.TryStatistics, monitoring, lifetime, capture.MaxStatisticsReportBytes);
            try
            {
            if (options.NativeAuthentication.Length != 0) throw new InvalidOperationException("v2_native_consumer");
            var identity = new KafkaAuthenticationIdentity(options.ScenarioId, options.RunId, stage.Role, settings["client.id"]);
            KafkaOAuthBearerSession session = options.TestHandlerRefreshPath
                ? authentication.CreateRefreshPathTestSession(identity, 5000, cancellation)
                : capture.CaptureAuthenticationMetadata
                    ? authentication.CreateObservedSession(identity, cancellation)
                    : authentication.CreateSession(identity, cancellation);
            capture.AttachAuthentication(session);
            IConsumer<byte[], byte[]> client = buildConsumer(authentication.CreateConsumerBuilder<byte[], byte[]>(new ConsumerConfig(settings.ToDictionary(pair => pair.Key, pair => pair.Value, StringComparer.Ordinal)), session)
                .SetLogHandler((_, value) => capture.Log(value)).SetErrorHandler((_, value) => capture.Error(value))
                .SetStatisticsHandler((_, value) => statistics(value)));
            lifetime?.MarkBuilt();
            return (client, session);
            }
            catch { lifetime?.MarkBuildFailed(); throw; }
        };
        metadata = (client, topic, timeout) =>
        {
            using IAdminClient admin = new DependentAdminClientBuilder(client.Handle).Build();
            Metadata result = admin.GetMetadata(topic, timeout);
            TopicMetadata selected = result.Topics.Single(value => value.Topic == topic);
            if (selected.Error.IsError) throw new KafkaException(selected.Error);
            if (selected.Partitions.Any(value => value.Error.IsError)) throw new KafkaException(selected.Partitions.First(value => value.Error.IsError).Error);
            return selected.Partitions.Select(value => value.PartitionId).Order().ToArray();
        };
        createProjectedFileSampler = () => authentication.CreateProjectedTokenFileObserver().Observe;
        admin = BuildAdmin;
        // The offer and control clients are not measured: they have no capture, no statistics and no monitoring lifetime.
        // Their handlers print nothing, because client log and error text holds the namespace host name.
        IProducer<byte[], byte[]> Unmeasured(IReadOnlyDictionary<string, string> settings, Action<LogMessage> log, CancellationToken cancellation)
        {
            var session = authentication.CreateSession(
                new KafkaAuthenticationIdentity(options.ScenarioId, options.RunId, stage.Role, settings["client.id"]), cancellation);
            return buildProducer(authentication.CreateProducerBuilder<byte[], byte[]>(new ProducerConfig(settings.ToDictionary(pair => pair.Key, pair => pair.Value, StringComparer.Ordinal)), session)
                .SetLogHandler((_, value) => log(value)).SetErrorHandler((_, _) => { }));
        }
        offerClient = Unmeasured;
        controlClient = (settings, cancellation) => Unmeasured(settings, _ => { }, cancellation);
    }
    internal ProbeV2SessionFactory(
        Func<IReadOnlyDictionary<string, string>, ProbeV2Capture, CancellationToken, IProducer<byte[], byte[]>> producer,
        Func<IReadOnlyDictionary<string, string>, ProbeV2Capture, CancellationToken, (IConsumer<byte[], byte[]> Client, KafkaOAuthBearerSession Authentication)> consumer,
        Func<IClient, string, TimeSpan, int[]> metadata,
        Func<Func<ProjectedTokenFileObservation>>? projectedFileSampler = null,
        bool testHandlerRefreshPath = false,
        Func<IClient, IAdminClient>? admin = null,
        Func<IReadOnlyDictionary<string, string>, Action<LogMessage>, CancellationToken, IDisposable>? offerClient = null,
        Func<IReadOnlyDictionary<string, string>, CancellationToken, IProducer<byte[], byte[]>>? controlClient = null)
    {
        this.producer = producer; this.consumer = consumer; this.metadata = metadata;
        this.admin = admin ?? BuildAdmin;
        this.offerClient = offerClient ?? ((_, _, _) => throw new InvalidOperationException("v2_offer_client_unavailable"));
        this.controlClient = controlClient ?? ((_, _) => throw new InvalidOperationException("v2_control_client_unavailable"));
        createProjectedFileSampler = projectedFileSampler ?? (() => throw new InvalidOperationException("v2_projected_sampler_unavailable"));
        this.testHandlerRefreshPath = testHandlerRefreshPath;
    }
    internal IProducer<byte[], byte[]> Producer(IReadOnlyDictionary<string, string> settings, ProbeV2Capture capture, CancellationToken token) => producer(settings, capture, token);
    internal (IConsumer<byte[], byte[]> Client, KafkaOAuthBearerSession Authentication) Consumer(IReadOnlyDictionary<string, string> settings, ProbeV2Capture capture, CancellationToken token) => consumer(settings, capture, token);
    internal int[] Metadata(IClient client, string topic, TimeSpan timeout) => metadata(client, topic, timeout);
    internal IAdminClient Admin(IClient client) => admin(client);
    internal IDisposable OfferClient(IReadOnlyDictionary<string, string> settings, Action<LogMessage> log, CancellationToken token) => offerClient(settings, log, token);
    internal IProducer<byte[], byte[]> ControlClient(IReadOnlyDictionary<string, string> settings, CancellationToken token) => controlClient(settings, token);
    private static IAdminClient BuildAdmin(IClient client) => new DependentAdminClientBuilder(client.Handle).Build();
    internal Func<ProjectedTokenFileObservation> CreateProjectedFileSampler() => createProjectedFileSampler();
    internal ProbeV2HandlerRefreshPath CreateHandlerRefreshPath(TimeProvider clock, int repeat, string clientId)
    {
        if (!testHandlerRefreshPath) throw new InvalidOperationException("v2_handler_refresh_disabled");
        return new(clock, repeat, clientId);
    }
}
