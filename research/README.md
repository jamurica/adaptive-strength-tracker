# Research workflow

[demo-data.md](demo-data.md) describes the synthetic history behind the README screenshots. It is demonstration material, not an experiment.

Keep experiments here as self-contained scripts or notebooks with dataset provenance and a reproducible manifest. Use an ignored local directory for private observations, large downloads and derived datasets. Publish a schema, revision or release identifier, sample construction rules, units, exclusions and license metadata with each experiment.

Each run records a label for synthetic or empirical inputs, generator seed where applicable, time cutoff, model version, configuration, selected outcome and metrics. Use expanding chronological windows and fit feature transforms on each training window. Benchmark against a naive or deterministic baseline. Report errors with sample counts and assess sensitivities by rep count, RIR availability, equipment and logging quality.

The first research experiment belongs to V0.2. Compare Epley, Brzycki and their average on controlled scenarios, then assess bias and error against credible empirical reference attempts before changing production coefficients. Tracked synthetic fixtures test software behavior.
