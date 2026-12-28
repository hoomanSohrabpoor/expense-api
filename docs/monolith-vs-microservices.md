# Monolithic vs Microservice Architecture

## 1. Introduction

Software architecture is the high-level structure of a system: how it is divided into parts, how those parts communicate, and how they are deployed. Architectural decisions are expensive to change later, because they shape the code, the infrastructure and even the way teams are organized.

Two architectural styles dominate discussions about backend systems. In a **monolithic architecture**, the whole application is built and deployed as one unit. In a **microservice architecture**, the application is built as a set of small services that run and are deployed independently and communicate over the network.

This report defines both styles and compares them on structure, authentication and security, scalability, cost, and operational topics such as complexity, testing, deployment, debugging and dependencies. It then reviews real-world experiences, applies the comparison to the Expense Management API in this repository, and ends with recommendations.

## 2. Definitions and Structural Differences

### 2.1 Monolithic architecture

A monolith is a single codebase that is built into a single deployable unit, such as one process, one executable or one container image. All features share the same memory space and usually the same database. Parts of the application call each other through ordinary function calls.

A monolith is still organized internally, typically into layers: an API or presentation layer, a business logic layer and a data access layer. What makes it a monolith is not poor organization but the fact that everything is **built, tested, deployed and scaled together**.

### 2.2 Modular monolith

A modular monolith is a middle ground. It is deployed as one unit, but its code is divided into modules with strict boundaries. Each module owns its own data and exposes a clear interface, and other modules may not reach into its internals. This keeps most of the simplicity of a monolith while preparing the code for a later split, if one is ever needed.

### 2.3 Microservice architecture

Martin Fowler and James Lewis describe microservices as an approach to developing a single application as a suite of small services, each running in its own process and communicating with lightweight mechanisms. In practice, a microservice system has these properties:

- Each service implements **one business capability**, for example users, payments or notifications.
- Each service runs in its **own process** and is **deployed independently**.
- Each service **owns its data**. Other services cannot read its database directly (the database-per-service pattern).
- Services communicate over the **network**, using HTTP/REST, gRPC or a message broker such as RabbitMQ or Kafka.
- A service is usually owned by **one small team** that builds, deploys and operates it.

Microservices need supporting infrastructure that a monolith does not: an API gateway, service discovery, a message broker, centralized logging and tracing, and usually a container orchestrator such as Kubernetes.

### 2.4 Structural comparison

| Aspect | Monolith | Microservices |
|---|---|---|
| Codebase | One codebase | One codebase (or repository) per service |
| Deployment unit | One artifact for the whole application | One artifact per service, deployed independently |
| Communication | In-process function calls | Network calls (REST, gRPC, messages) |
| Database | Usually one shared database | A separate database per service |
| Technology stack | One language and framework | Can differ per service |
| Transactions | Local ACID transactions across features | Distributed; needs sagas and eventual consistency |
| Failure isolation | A crash can stop the whole application | A failing service can be isolated |
| Team organization | Teams share one codebase | One team per service or group of services |

*Table 1. Structural differences between the two architectures.*

## 3. Authentication and Security

### 3.1 Security in a monolith

A monolith has **one entry point and one trust boundary**. Authentication is implemented once, usually with server-side sessions or JSON Web Tokens (JWT), and every request is checked in the same process. Authorization checks are ordinary function calls, and calls between parts of the application never leave the process, so they cannot be intercepted on the network.

This makes security easier to get right: there is one login flow, one place to store secrets, one set of security headers and one place to audit. The Expense Management API follows this model: passwords are hashed with bcrypt, JWT access and refresh tokens are stored in HttpOnly cookies, and all checks happen inside the same FastAPI application.

The main weakness is the **blast radius**. All code runs with the same privileges and the same database credentials, so a single vulnerability, such as an injection flaw in a rarely used feature, can expose all of the data.

### 3.2 Security in microservices

In a microservice system, a request may pass through many services, and every network hop is a potential point of attack. Security therefore has to be designed for the system as a whole. Common practices are:

- **Centralized identity provider.** A dedicated service (for example Keycloak, Auth0 or AWS Cognito) authenticates users and issues tokens using OAuth 2.0 and OpenID Connect. Individual services do not handle passwords.
- **API gateway.** A single public entry point validates tokens, terminates TLS, applies rate limits and forwards requests to internal services.
- **Token propagation.** Services receive the user's JWT and verify its signature locally with the identity provider's public keys, so they do not need to call the identity service on every request. Asymmetric signatures (RS256 or ES256) are used so that services can verify tokens without being able to create them.
- **Service-to-service authentication.** Internal calls are authenticated with mutual TLS (mTLS), often handled by a service mesh such as Istio or Linkerd. This follows the zero-trust principle: the internal network is not trusted just because it is internal.
- **Least privilege.** Each service has its own database credentials and permissions, so a compromised service exposes only its own data.
- **Secrets management.** Secrets are stored in a dedicated system such as HashiCorp Vault or a cloud secret manager, not in each service's configuration.

These practices reduce the blast radius but create new challenges: the attack surface is larger, there is more configuration to get wrong, authorization rules must stay consistent across services, revoking stateless tokens is harder, and audit logs must be collected from many places.

### 3.3 Security comparison

| Aspect | Monolith | Microservices |
|---|---|---|
| Entry points | One | Many (reduced to one public entry with a gateway) |
| Authentication | Implemented once in the application | Central identity provider plus token checks in every service |
| Internal calls | In-process, never on the network | Network calls that must be authenticated (mTLS) |
| Blast radius | Large: one flaw can expose everything | Smaller: limited to the compromised service |
| Attack surface | Small | Large |
| Configuration risk | Low | High: many services, certificates and policies |
| Typical tools | Sessions or JWT, security headers | OAuth 2.0, OIDC, API gateway, service mesh, Vault |

*Table 2. Authentication and security in the two architectures.*

## 4. Scalability

**Vertical scaling** means giving a server more CPU and memory. **Horizontal scaling** means running more copies of the application behind a load balancer. Both architectures can scale horizontally, but in different ways.

### 4.1 Scaling a monolith

A stateless monolith scales well horizontally: more identical copies are started and a load balancer spreads requests between them. The Expense Management API is stateless, because user sessions live in JWT cookies, cached data lives in Redis and persistent data lives in PostgreSQL, so any copy can serve any request.

The limitation is that **everything scales together**. If only one feature is under heavy load, every copy still contains and loads all the other features. The shared database often becomes the bottleneck, because every copy uses it for every feature.

### 4.2 Scaling microservices

Microservices can be scaled **independently**. A read-heavy service can run twenty copies while a rarely used one runs two, and each service can use hardware that fits its work, for example CPU-optimized machines for a service that hashes passwords. Each service can also choose the database that fits its data and scale it separately.

The cost is overhead: every network call adds latency and serialization work, and a slow service can cause failures to cascade through the services that depend on it. Microservice systems therefore need autoscaling, timeouts, retries and circuit breakers.

### 4.3 Scaling the development team

Scalability also applies to people. In a large monolith, many developers change the same codebase, so merge conflicts, long test runs and coordinated releases slow everyone down. Microservices let independent teams release on their own schedule. Conway's law states that systems tend to mirror the communication structure of the organization that builds them, which is why microservices tend to suit organizations with many independent teams.

### 4.4 Evidence from this project

The load tests run on the Expense Management API with Locust showed that the login and register endpoints take about 280 ms per request, because bcrypt is deliberately CPU-heavy, while most other endpoints answer in 10 to 50 ms. In a microservice design, an authentication service could be scaled on its own. In the current monolith, the same goal is reached by adding worker processes or copies of the whole application, which is simpler and was sufficient: 100 simultaneous users produced no errors.

| Aspect | Monolith | Microservices |
|---|---|---|
| Unit of scaling | The whole application | Each service separately |
| Resource efficiency | Lower: unused features are replicated too | Higher: only busy services get more copies |
| Database scaling | One shared database | Each service scales its own data store |
| Network overhead | None between features | Latency and serialization on every call |
| Team scaling | Coordination gets harder as the team grows | Teams work and release independently |

*Table 3. Scalability of the two architectures.*

## 5. Implementation, Maintenance and Development Costs

### 5.1 Implementation cost

A monolith is cheaper and faster to start. It needs one repository, one build pipeline, one deployment and one database. A microservice system needs a significant investment before the first feature is delivered: designing service boundaries and API contracts, and setting up an API gateway, a message broker, container orchestration, a pipeline for every service and a monitoring stack.

### 5.2 Infrastructure cost

A monolith runs on a small number of servers with one database. Every microservice adds its own runtime overhead (containers, baseline memory, its own database), plus network traffic between services and the cost of the orchestration and observability platforms. At very large scale, independent scaling can reduce waste, but for most systems a microservice deployment costs more to run. The Amazon Prime Video case in Section 7 shows how large the difference can be.

### 5.3 Maintenance cost

As a monolith grows, it can turn into a "big ball of mud": modules depend on each other in unclear ways, builds and test suites become slow, and every release carries the risk of breaking an unrelated feature. Upgrading a shared library affects the whole application at once.

A microservice is small and easier to understand on its own, but the system as a whole has many moving parts. Teams must version APIs and keep them backward compatible, keep dependencies up to date in many repositories, and investigate failures that span several services. In practice this requires a dedicated platform or DevOps team.

### 5.4 Development speed over time

A monolith is usually fastest at the beginning and can slow down as it grows. Microservices are slower at the beginning because of the infrastructure work, but they can keep large organizations fast later, when many teams would otherwise block each other.

| Cost area | Monolith | Microservices |
|---|---|---|
| Initial development | Low | High: infrastructure before features |
| Infrastructure | Low: few servers, one database | Higher: many runtimes, databases and platforms |
| Required skills | General backend development | Distributed systems, containers, DevOps |
| Small change | Simple, but the whole app is redeployed | Simple if it stays inside one service |
| Change across features | One commit and one deploy | Coordinated changes to several services |
| Maintenance at large scale | Grows with codebase size | Grows with the number of services |

*Table 4. Cost comparison.*

## 6. Other Important Considerations

### 6.1 Complexity

Microservices do not remove complexity; they move it. In a monolith, the complexity is in the code. In microservices, much of it moves into the network and operations: partial failures, timeouts, retries, message ordering and data that is only eventually consistent. These distributed-system problems are often harder to reason about than code complexity.

### 6.2 Testing

In a monolith, integration and end-to-end tests run in one process. The Expense Management API has 62 automated tests that cover the real endpoints, the database layer, the cache and the error handling through FastAPI's TestClient in a few seconds.

In microservices, unit tests per service are easy, but testing a full user flow requires many services to run together. Teams use contract testing (for example with Pact) to check that services agree on their APIs, plus shared test environments that are expensive to maintain.

### 6.3 Deployment

A monolith produces one artifact and has a simple pipeline, but every change, however small, redeploys the whole application, and a rollback rolls back everything. Microservices allow independent deployments with a smaller risk per release, and techniques such as canary and blue-green deployments can be applied per service. In return, services must stay backward compatible with each other, and an orchestrator such as Kubernetes is usually required.

### 6.4 Debugging and observability

In a monolith there is one log stream, a stack trace shows the full path of a failed request, and a debugger can follow the request from start to end. In microservices, one user request may cross many services. Finding a problem requires correlation IDs, distributed tracing (OpenTelemetry, Jaeger), centralized logging and metrics (Prometheus, Grafana), and error monitoring such as Sentry in every service.

### 6.5 Dependencies and coupling

A monolith risks tight coupling inside the code, where any module can call any other. Microservices enforce loose coupling at the code level, but introduce runtime coupling through network calls. A common anti-pattern is the **distributed monolith**: services that cannot be deployed independently because they depend too closely on each other. It combines the costs of microservices with the inflexibility of a monolith.

### 6.6 Data management and consistency

A monolith with one database can update several tables in a single ACID transaction. With a database per service, an operation that spans services cannot use one transaction. It needs patterns such as sagas (a sequence of local transactions with compensating actions) and the transactional outbox, and the data is only eventually consistent. Reports that combine data from several services also become harder.

### 6.7 Technology diversity and performance

Microservices allow each service to use the best language and database for its job, at the cost of a wider range of skills the organization must maintain. A monolith keeps one stack, which simplifies hiring and knowledge sharing. In terms of raw performance, an in-process function call is many orders of magnitude faster than a network call, so a request that crosses many services pays a latency cost that a monolith never pays.

### 6.8 Reliability

In a monolith, a memory leak or crash in one feature can take down the whole application. In microservices, a failure can be contained to one service if timeouts and circuit breakers are designed carefully, but the system also has many more components that can fail.

## 7. Real-World Experiences

**Netflix** began moving from a monolithic application in its own data centers to microservices on Amazon Web Services after a major database corruption in 2008 stopped DVD shipments for three days. The migration took about seven years and was completed in 2016. It allowed Netflix to scale to a global streaming audience with many independent teams, but it required large investment in tooling, much of which Netflix later released as open source.

**Amazon Prime Video** published in 2023 that its service for monitoring audio and video quality had been built as distributed serverless components. The design hit scaling limits and was expensive because of the data passed between components. Moving it into a single process, effectively a monolith, reduced the infrastructure cost of that service by over 90%.

**Segment** described in 2018 how it had split its system into more than a hundred microservices, one for each data destination. The overhead of maintaining so many services and their shared libraries slowed the team down, so it consolidated them back into a single service and regained productivity.

**Shopify** runs one of the largest Ruby on Rails monoliths. Instead of splitting it into microservices, it chose a modular monolith and enforced boundaries between components inside a single codebase.

The common lesson is that the right architecture depends on the problem, the scale and the team. Microservices solved real problems at Netflix, while the same style created unnecessary cost and complexity at Prime Video and Segment.

## 8. Applying the Comparison to the Expense Management API

### 8.1 Current design

The Expense Management API is a monolith. It is one FastAPI application, organized into modules for authentication (auth.py), caching (cache.py), translations (i18n.py), error handling (exceptions.py) and the database models. It uses one PostgreSQL database and one Redis cache, is built into one Docker image, is tested and deployed by one CI/CD pipeline, and runs as one service on Render.

### 8.2 Why a monolith fits

- The team is one developer and the domain is small and well understood.
- The load tests showed no errors with 100 simultaneous users on a single machine.
- One service fits the free hosting tier; several services and databases would not.
- All features are tested together in seconds, and deployment is one step.
### 8.3 What a microservice version would look like

If the project grew, a natural split would be:

- **Auth service:** registration, login and token issuing, with its own users database.
- **Expense service:** expenses and categories, with its own database, verifying tokens locally.
- **API gateway:** a single public entry point in front of both services.

This split would require several changes: tokens would have to be signed asymmetrically (RS256) so the expense service could verify them without holding the signing secret; the foreign key from expenses to users would disappear, because the data would live in different databases; and each service would need its own pipeline, monitoring and distributed tracing. At the current size, this would add significant work without a clear benefit.

### 8.4 Recommended path

The recommended path is to evolve the project into a **modular monolith**, for example by moving the code into auth and expenses packages with clear interfaces, and to extract a separate service only when one part has clearly different scaling, release or team needs.

## 9. Conclusion and Recommendations

Neither architecture is better in general. A monolith offers simplicity: fast development, easy testing and debugging, simple deployment, strong data consistency and low cost. Its weaknesses appear as the codebase and the team grow. Microservices offer independent scaling, independent deployment and team autonomy, and they limit the impact of failures and security breaches, but they pay for this with distributed-system complexity, higher infrastructure and operations cost, and harder testing and debugging.

Based on this research, the following recommendations apply:

1. **Start with a monolith, preferably a modular one,** for new products, small teams and domains that are still changing. Martin Fowler calls this approach Monolith First.
2. **Consider microservices** when several teams need to release independently, when parts of the system have very different scaling needs, and when the domain boundaries are stable.
3. **Adopt microservices only with operational maturity:** automated CI/CD, containers and orchestration, centralized logging, tracing and monitoring, and an on-call process.
4. **Avoid the distributed monolith.** If services must always be deployed together, they should be one service.
5. **Whatever the choice,** keep services stateless, automate tests, deploy through a pipeline and monitor production. These practices make any later change of architecture much easier.
| Situation | Recommended architecture |
|---|---|
| New product, small team, changing requirements | Monolith or modular monolith |
| Growing codebase, one or two teams | Modular monolith |
| Many teams that need independent releases | Microservices |
| Parts with very different load or hardware needs | Extract those parts as services |
| Limited DevOps experience or budget | Monolith |

*Table 5. Summary of recommendations.*

## References

1. Fowler, M. and Lewis, J. (2014). Microservices. martinfowler.com/articles/microservices.html
2. Fowler, M. (2015). MonolithFirst. martinfowler.com/bliki/MonolithFirst.html
3. Newman, S. (2021). Building Microservices, 2nd edition. O'Reilly Media.
4. Richardson, C. (2018). Microservices Patterns. Manning Publications. See also microservices.io.
5. Conway, M. E. (1968). How Do Committees Invent? Datamation, 14(4).
6. Netflix Technology Blog (2016). Completing the Netflix Cloud Migration.
7. Prime Video Tech (2023). Scaling up the Prime Video audio/video monitoring service and reducing costs by 90%.
8. Segment Engineering (2018). Goodbye Microservices: From 100s of problem children to 1 superstar.
9. Shopify Engineering (2019). Deconstructing the Monolith: Designing Software that Maximizes Developer Productivity.
10. OAuth 2.0 (RFC 6749) and OpenID Connect Core 1.0 specifications.
