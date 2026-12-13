# Best Buy Cloud-Native Retail Store

**CST8915 Final Project | Algonquin College**

**Author:** Morgan Wahome Githae

**Video Demonstration:** [YouTube link to be added]

---

## 1. Project Overview

This project implements a cloud-native electronics store where customers can place orders, employees can fulfill orders, and managers can monitor sales performance.

The application consists of three independently deployable containerized components hosted on Azure Kubernetes Service (AKS). Azure-managed services provide persistent data storage, asynchronous messaging, event streaming and business analytics.

### Project Objectives

- Develop a functional cloud-native retail application.
- Deploy containerized application components to Azure Kubernetes Service.
- Integrate managed database and messaging services.
- Implement independent CI/CD pipelines for each application component.
- Generate meaningful business insights using application-generated data.
- Evaluate Azure infrastructure costs and architectural trade-offs.

### Application Interfaces

| Interface | Functionality |
|---|---|
| Customer Storefront | Browse products, add items to a shopping cart, calculate totals and submit orders. |
| Employee Portal | Retrieve customer orders, initiate fulfillment and monitor order status. |
| Manager Dashboard | Monitor sales revenue, fulfilled orders, units sold and revenue by product category. |

---

## 2. Cloud Architecture

![Best Buy Cloud Architecture](diagrams/BestBuy-Architecture.png.png)

The application is hosted on AKS in **Mexico Central**, while the managed database, messaging and analytics services are deployed in **Sweden Central**.

Mexico Central was selected for AKS due to subscription and VM SKU availability constraints. Sweden Central was selected for the remaining Azure-managed services.

### Application and Data Flow

1. The customer accesses the Nginx storefront and submits an order through the Order Service REST API.
2. The Order Service validates the products and quantities, calculates the order total and stores the order in Azure Cosmos DB with a `Pending` status.
3. An employee initiates fulfillment through the Employee Portal.
4. The Order Service publishes the fulfillment request to Azure Service Bus.
5. The Fulfillment Service consumes the message and updates the order status in Cosmos DB to `Fulfilled`.
6. The Fulfillment Service publishes an `order_fulfilled` event to Azure Event Hubs.
7. Azure Stream Analytics processes fulfillment events using 30-second tumbling windows.
8. Aggregated sales results are written to Azure Blob Storage.
9. The Order Service retrieves the processed analytics through a REST API.
10. The Manager Dashboard displays the results and automatically refreshes every 15 seconds.

### Technology Stack

| Layer | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Web Server | Nginx |
| Backend API | Python, Flask, Gunicorn |
| Background Processing | Python |
| Containerization | Docker |
| Container Orchestration | Azure Kubernetes Service |
| Database | Azure Cosmos DB for NoSQL |
| Message Broker | Azure Service Bus |
| Event Streaming | Azure Event Hubs |
| Stream Processing | Azure Stream Analytics |
| Analytics Storage | Azure Blob Storage |
| Source Control | GitHub |
| CI/CD | GitHub Actions |
| Container Registry | Docker Hub |
| Automated Testing | Pytest and frontend smoke tests |

---

## 3. Application Components

### 3.1 Order Service

The Order Service provides REST API endpoints for product retrieval, order creation, order management, fulfillment requests and business analytics.

Its responsibilities include:

- Managing the product catalogue.
- Validating customer orders.
- Calculating order totals using integer cents.
- Persisting orders in Cosmos DB.
- Publishing fulfillment requests to Service Bus.
- Retrieving processed analytics from Blob Storage.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Checks service availability. |
| GET | `/api/products` | Retrieves the product catalogue. |
| GET | `/api/orders` | Retrieves customer orders. |
| GET | `/api/orders/<id>` | Retrieves a specific order. |
| POST | `/api/orders` | Creates a customer order. |
| POST | `/api/orders/<id>/fulfill` | Queues an order for fulfillment. |
| GET | `/api/analytics` | Retrieves aggregated business analytics. |

### 3.2 Fulfillment Service

The Fulfillment Service operates as a background worker that processes fulfillment requests asynchronously.

Its responsibilities include:

- Listening to the Azure Service Bus fulfillment queue.
- Retrieving order information from Cosmos DB.
- Updating order status to `Fulfilled`.
- Publishing completed-order events to Azure Event Hubs.
- Recording analytics publication status.
- Handling failed messages and reducing duplicate processing.

### 3.3 Storefront

The storefront provides three browser-based interfaces:

- Customer Storefront
- Employee Portal
- Manager Dashboard

Nginx serves the static frontend files and forwards API requests to the Order Service through Kubernetes internal networking.

Product images are stored locally within the container rather than retrieved from external websites at runtime.

### Source Code, Docker Images and CI/CD Pipelines

| Component | Source Code | Docker Hub | GitHub Actions |
|---|---|---|---|
| Order Service | [Source](order-service/) | [Docker Image](https://hub.docker.com/r/morgangithae/bestbuy-order-service/tags) | [Successful Pipeline](https://github.com/divine-wander/Best-Buy-Final-Project/actions/runs/49046883430) |
| Fulfillment Service | [Source](fulfillment-service/) | [Docker Image](https://hub.docker.com/r/morgangithae/bestbuy-fulfillment-service/tags) | [Successful Pipeline](https://github.com/divine-wander/Best-Buy-Final-Project/actions/runs/49046883632) |
| Storefront | [Source](store-front/) | [Docker Image](https://hub.docker.com/r/morgangithae/bestbuy-store-front/tags) | [Successful Pipeline](https://github.com/divine-wander/Best-Buy-Final-Project/actions/runs/49046883502) |

The linked workflow runs represent the first verified successful CI/CD executions for all three application components. The Order Service and Storefront were subsequently updated to include the Manager Dashboard.

Additional workflow executions are available under [GitHub Actions](https://github.com/divine-wander/Best-Buy-Final-Project/actions).

---

## 4. Azure Service Selection and Design Rationale

### Azure Resource Configuration

| Resource | Resource Name | Region | Configuration |
|---|---|---|---|
| Resource Group | `best-buy-rg` | Sweden Central | Project resource organization |
| Kubernetes Service | `best-buy-aks` | Mexico Central | Free tier |
| Cosmos DB | `best-buy-cosmos-mwg` | Sweden Central | Serverless NoSQL |
| Service Bus | `best-buy-sb-mwg` | Sweden Central | Basic |
| Event Hubs | `best-buy-eh-mwg` | Sweden Central | Basic, 1 throughput unit |
| Stream Analytics | `best-buy-analytics-mwg` | Sweden Central | Standard V2 |
| Storage Account | `bestbuystmwg` | Sweden Central | StorageV2, Standard LRS, Hot |

### Service Justification and Trade-offs

| Azure Service | Justification | Trade-off |
|---|---|---|
| Azure Kubernetes Service | Supports independent deployment, container orchestration, scalability and automated application updates. | Requires more operational management than Azure Container Apps. The Free tier does not provide a financially backed control-plane uptime SLA. |
| Azure Cosmos DB | Serverless NoSQL storage accommodates flexible order documents and variable workloads without managing database servers. | Costs depend on request unit consumption. Cross-partition queries can become expensive as the dataset grows. |
| Azure Service Bus | Decouples order management from fulfillment, allowing requests to be processed asynchronously. | The Basic tier lacks advanced features such as duplicate detection. |
| Azure Event Hubs | Separates business event ingestion from transactional order processing. | Provisioned throughput introduces ongoing charges even during periods of low activity. |
| Azure Stream Analytics | Provides SQL-based stream processing without maintaining custom analytics infrastructure. | Continuous processing introduces hourly compute costs. |
| Azure Blob Storage | Provides inexpensive and persistent storage for processed analytics results. | Repeatedly scanning historical files becomes inefficient as data volumes increase. |
| Azure Load Balancer | Supports outbound AKS connectivity to managed services and the container registry. | Introduces additional networking costs. |

### Kubernetes Cluster Configuration

| Setting | Configuration |
|---|---|
| Cluster Name | `best-buy-aks` |
| Region | Mexico Central |
| Pricing Tier | Free |
| System Node Pool | `masterpool` |
| Worker Node Pool | `workerspool` |
| VM Size | Standard_D2as_v4 |
| Total Nodes | 2 |
| Total vCPUs | 4 |
| Total Memory | 16 GB |
| Operating System | Linux |
| Managed OS Disks | 2 × 128 GB |
| Load Balancer | Standard |
| Networking | Azure CNI Overlay |

The cross-region architecture reflects the resource availability constraints encountered during implementation. A production deployment would preferably consolidate services into the same region where possible to reduce latency and data transfer costs.

---

## 5. Kubernetes Deployment

### Prerequisites

- Azure subscription
- Azure CLI
- Kubernetes CLI (`kubectl`)
- Docker
- Git and GitHub CLI
- Python 3.14
- Access to the project repository and Docker Hub images

### Managed Service Configuration

| Service | Configuration |
|---|---|
| Cosmos DB Database | `bestbuy-db` |
| Cosmos DB Container | `orders` |
| Cosmos DB Partition Key | `/id` |
| Service Bus Queue | `fulfillment-queue` |
| Service Bus Send Policy | `order-sender` |
| Service Bus Listen Policy | `fulfillment-listener` |
| Event Hub | `order-events` |
| Event Hub Send Policy | `fulfillment-sender` |
| Event Hub Listen Policy | `analytics-listener` |
| Event Hub Partitions | 2 |
| Event Hub Retention | 24 hours |
| Blob Storage Container | `analytics-results` |

### Deployment Files

The [Deployment Files](Deployment%20Files/) directory contains the Kubernetes configurations required to deploy the application.

| File | Purpose |
|---|---|
| `config-maps.yaml` | Stores non-sensitive application configuration. |
| `secrets.example.yaml` | Provides a template for application credentials. |
| `bestbuy-all-in-one.yaml` | Defines application deployments and Kubernetes services. |
| `ci-cd-rbac.yaml` | Configures restricted GitHub Actions deployment permissions. |

### Connect to the Kubernetes Cluster

```powershell
git clone https://github.com/divine-wander/Best-Buy-Final-Project.git

cd Best-Buy-Final-Project

az login

az aks get-credentials --resource-group best-buy-rg --name best-buy-aks --overwrite-existing

kubectl config current-context

kubectl get nodes
```

### Configure Kubernetes Secrets

Copy the Secret template to a local ignored file:

```powershell
Copy-Item "Deployment Files/secrets.example.yaml" "Deployment Files/secrets.yaml"

git check-ignore "Deployment Files/secrets.yaml"
```

Populate the placeholders with valid credentials from the corresponding Azure resources.

The analytics storage credential must contain an HTTPS-only container SAS URL with Read and List permissions.

Actual credentials must not be committed to GitHub. Confirm that the populated Secret file is ignored by Git before adding sensitive values.

### Deploy the Application

```powershell
kubectl apply -f "Deployment Files/config-maps.yaml"

kubectl apply -f "Deployment Files/secrets.yaml"

kubectl apply -f "Deployment Files/bestbuy-all-in-one.yaml"
```

Verify the deployment:

```powershell
kubectl get deployments

kubectl get pods -o wide

kubectl get services
```

### Verified Deployment Results

| Application Component | Ready Replicas | Status |
|---|---:|---|
| Order Service | 1/1 | Running |
| Fulfillment Service | 1/1 | Running |
| Storefront | 1/1 | Running |

The fulfillment worker uses a single replica and a `Recreate` deployment strategy to avoid overlapping worker instances during application updates.

### Final Verified Container Versions

| Component | Docker Image Tag |
|---|---|
| Order Service | `0347b112a2e6e946122d43a4279af631464932fb` |
| Fulfillment Service | `94b27034368e86cccdf4d93a1125923e6da28af8` |
| Storefront | `0347b112a2e6e946122d43a4279af631464932fb` |

The Kubernetes deployment manifest was synchronized with the successfully deployed CI/CD image versions in commit `bc016bf`.

### Access the Application

The application uses internal Kubernetes ClusterIP services and is accessed through port forwarding.

```powershell
kubectl port-forward service/store-front 8080:80
```

| Interface | URL |
|---|---|
| Customer Storefront | http://localhost:8080 |
| Employee Portal | http://localhost:8080/admin.html |
| Manager Dashboard | http://localhost:8080/dashboard.html |

### Verify API Functionality

```powershell
Invoke-RestMethod "http://localhost:8080/api/products"

Invoke-RestMethod "http://localhost:8080/api/orders"

Invoke-RestMethod "http://localhost:8080/api/analytics" | ConvertTo-Json -Depth 5
```

Verify the fulfillment worker:

```powershell
kubectl logs deployment/fulfillment-service --tail=30
```

---

## 6. Continuous Integration and Continuous Delivery

Three independently triggered GitHub Actions workflows were implemented using a shared reusable pipeline.

Each pipeline executes four primary stages:

**Build → Test → Release → Deploy**

### Pipeline Stages

| Stage | Description |
|---|---|
| Build | Builds the application's Docker image. |
| Test | Executes automated Python tests or frontend smoke tests. |
| Release | Publishes the verified image to Docker Hub using the Git commit SHA as its tag. |
| Deploy | Updates the corresponding AKS deployment and verifies the rollout. |

### Workflow Files

| Workflow | Configuration |
|---|---|
| Reusable Pipeline | [reusable-pipeline.yaml](.github/workflows/reusable-pipeline.yaml) |
| Order Service | [order-service.yaml](.github/workflows/order-service.yaml) |
| Fulfillment Service | [fulfillment-service.yaml](.github/workflows/fulfillment-service.yaml) |
| Storefront | [store-front.yaml](.github/workflows/store-front.yaml) |

Path-based workflow triggers ensure that changes to one application component do not unnecessarily rebuild the other components.

Manual execution is also supported through `workflow_dispatch`.

### CI/CD Credentials

GitHub repository secrets are used to protect authentication credentials.

| GitHub Secret | Purpose |
|---|---|
| `DOCKERHUB_USERNAME` | Docker Hub account authentication. |
| `DOCKERHUB_TOKEN` | Docker Hub image publication. |
| `KUBE_CONFIG` | Restricted Kubernetes deployment access. |

A dedicated Kubernetes service account, `github-deployer`, was configured using Role-Based Access Control (RBAC).

```powershell
kubectl apply -f "Deployment Files/ci-cd-rbac.yaml"
```

The account is permitted to read deployment information and patch the three application deployments without requiring unrestricted Azure administrator access.

For the academic prototype, a temporary Kubernetes token was generated and stored in the repository's GitHub Actions secrets.

```powershell
$deployToken = kubectl create token github-deployer --namespace default --duration=8h

$clusterConfig = kubectl config view --raw --minify -o json | ConvertFrom-Json

$ciConfig = @{apiVersion="v1";kind="Config";clusters=@(@{name="best-buy-aks";cluster=$clusterConfig.clusters[0].cluster});contexts=@(@{name="github-deployer";context=@{cluster="best-buy-aks";user="github-deployer";namespace="default"}});users=@(@{name="github-deployer";user=@{token=$deployToken}});"current-context"="github-deployer"} | ConvertTo-Json -Depth 10 -Compress

$ciConfig | gh secret set KUBE_CONFIG

Remove-Variable deployToken,ciConfig,clusterConfig
```

The temporary credential must be renewed when it expires. A production implementation would use short-lived federated identity rather than manually maintaining Kubernetes access tokens.

### CI/CD Verification

| Component | Build | Test | Release | Deploy |
|---|---|---|---|---|
| Order Service | Passed | Passed | Passed | Passed |
| Fulfillment Service | Passed | Passed | Passed | Passed |
| Storefront | Passed | Passed | Passed | Passed |

All three pipelines successfully completed their build, test, release and deployment stages.

Commit-specific image tags provide traceability between source code, published images and Kubernetes deployments.

---

## 7. Automated Testing

Automated tests were implemented to verify order management, fulfillment processing and analytics calculations.

### Test Results

| Component | Test Coverage | Result |
|---|---|---:|
| Order Service | Health endpoint, product retrieval, order validation, order creation and fulfillment requests | 8/8 |
| Analytics API | Sales aggregation and empty analytics handling | 2/2 |
| Fulfillment Service | Event creation, fulfillment processing and duplicate handling | 3/3 |
| **Total** | | **13/13 Passed** |

The frontend pipeline also verifies:

- JavaScript syntax.
- Nginx availability.
- Customer storefront availability.
- Employee Portal availability.
- Availability of all eight product images.

The Python tests use mocked dependencies. Live integration testing was performed separately against the Azure-hosted application.

### Execute Tests Locally

```powershell
python -m venv .venv

.\.venv\Scripts\Activate.ps1

python -m pip install -r order-service/requirements.txt -r fulfillment-service/requirements.txt

python -m pytest order-service -v

python -m pytest fulfillment-service -v
```

---

## 8. Business Analytics

### Business Question

**Which product categories generate the most revenue from fulfilled customer orders?**

Understanding category performance allows management to identify high-performing products, support inventory planning and make informed retail decisions.

### Analytics Architecture

The Fulfillment Service generates events whenever customer orders are successfully fulfilled.

These events are published to Azure Event Hubs and processed by Azure Stream Analytics. Aggregated results are stored in Azure Blob Storage and displayed through the Manager Dashboard.

### Stream Analytics Configuration

| Setting | Configuration |
|---|---|
| Job Name | `best-buy-analytics-mwg` |
| Region | Sweden Central |
| SKU | Standard V2 |
| Input Alias | `orderinput` |
| Event Hub | `order-events` |
| Consumer Group | `$Default` |
| Output 1 | `salestotals` |
| Output 2 | `categorysales` |
| Storage Container | `analytics-results` |
| Reporting Window | 30 seconds |
| Serialization Format | JSON |
| Output Format | Line-separated JSON |

### Stream Analytics Queries

The complete queries are available in [analytics/queries.sql](analytics/queries.sql).

#### Overall Sales Metrics

```sql
SELECT
    System.Timestamp() AS window_end,
    COUNT(*) AS fulfilled_orders,
    SUM(total_cents) AS revenue_cents,
    SUM(total_quantity) AS units_sold
INTO salestotals
FROM orderinput
WHERE event_type = 'order_fulfilled'
GROUP BY TumblingWindow(second, 30);
```

#### Category Sales Metrics

```sql
SELECT
    System.Timestamp() AS window_end,
    item.ArrayValue.category AS category,
    SUM(item.ArrayValue.subtotal_cents) AS revenue_cents,
    SUM(item.ArrayValue.quantity) AS units_sold
INTO categorysales
FROM orderinput
CROSS APPLY GetArrayElements(orderinput.items) AS item
WHERE orderinput.event_type = 'order_fulfilled'
GROUP BY
    item.ArrayValue.category,
    TumblingWindow(second, 30);
```

### Analytics Accuracy Verification

A controlled customer order was created and fulfilled to independently validate the analytics results.

| Product | Category | Quantity | Unit Price (CAD) | Subtotal (CAD) |
|---|---|---:|---:|---:|
| Samsung 55-inch TV | Televisions | 1 | $599.99 | $599.99 |
| Sony Wireless Headphones | Audio | 2 | $299.99 | $599.98 |
| Logitech Wireless Mouse | Accessories | 2 | $49.99 | $99.98 |
| **Total** | | **5** | | **$1,299.95** |

The resulting Stream Analytics output files were downloaded from Azure Blob Storage and compared against the expected values.

#### Actual Overall Sales Output

```json
{
    "window_end": "2026-12-13T00:53:00.0000000Z",
    "fulfilled_orders": 1,
    "revenue_cents": 129995.0,
    "units_sold": 5.0
}
```

#### Actual Category Sales Output

```json
{"window_end":"2026-12-13T00:53:00.0000000Z","category":"Televisions","revenue_cents":59999.0,"units_sold":1.0}
{"window_end":"2026-12-13T00:53:00.0000000Z","category":"Audio","revenue_cents":59998.0,"units_sold":2.0}
{"window_end":"2026-12-13T00:53:00.0000000Z","category":"Accessories","revenue_cents":9998.0,"units_sold":2.0}
```

### Expected vs. Actual Results

| Metric | Expected | Actual | Result |
|---|---:|---:|---|
| Fulfilled Orders | 1 | 1 | Match |
| Total Revenue | $1,299.95 | $1,299.95 | Match |
| Units Sold | 5 | 5 | Match |
| Televisions Revenue | $599.99 | $599.99 | Match |
| Audio Revenue | $599.98 | $599.98 | Match |
| Accessories Revenue | $99.98 | $99.98 | Match |
| Top Category | Televisions | Televisions | Match |

All expected values matched the actual Stream Analytics output for the controlled order.

### Manager Dashboard Verification

A second customer order containing six PlayStation 5 units was subsequently fulfilled.

The additional order generated:

```text
6 × $649.99 = $3,899.94
```

The Manager Dashboard automatically updated to display:

| Metric | Verified Result |
|---|---:|
| Total Revenue | $5,199.89 |
| Fulfilled Orders | 2 |
| Units Sold | 11 |
| Top Category | Gaming |
| Product Categories | 4 |

The dashboard also confirmed that its analytics outputs were synchronized.

These results demonstrate that the dashboard consumes actual application-generated data rather than simulated or hardcoded values.

The reported revenue represents fulfilled-order sales, not accounting profit or settled payment revenue.

---

## 9. Monthly Azure Cost Estimate

### Pricing Scenario

The following estimate represents the monthly infrastructure cost of supporting **10,000 customer orders per month**, using pay-as-you-go Azure pricing before student credits.

This is a research-based planning estimate rather than an official Azure Pricing Calculator quotation. Where exact regional prices were unavailable, indicative reference rates or explicit pricing assumptions were used.

### Workload Assumptions

| Parameter | Monthly Estimate |
|---|---:|
| Customer Orders | 10,000 |
| Fulfilled Orders | 10,000 |
| Average Orders per Day | 333 |
| Average Units per Order | 3 |
| Total Units Sold | 30,000 |
| Operating Hours | 730 |
| AKS Nodes | 2 |
| Managed OS Disks | 2 × 128 GB |
| Cosmos DB Request Units | 5 million |
| Cosmos DB Storage | 1 GB |
| Service Bus Operations | 100,000 |
| Event Hubs Incoming Events | 10,000 |
| Event Hubs Throughput Units | 1 |
| Stream Analytics V2 Units | 1 assumed |
| Blob Storage Capacity | 1 GB |
| Blob Storage Write Operations | 50,000 |
| Blob Storage Read Operations | 900,000 |
| Blob Storage List Operations | 100,000 |
| Cross-region Data Transfer | 5 GB |
| Currency Conversion | USD 1 = CAD 1.40 |
| Student Credits | Excluded |

The workload assumptions are intended for budgeting and have not been validated through a production-scale load test.

### Estimated Monthly Infrastructure Cost

All calculation rates are in USD, with the final column converted to CAD using the assumed exchange rate.

| Azure Service | Region | Monthly Calculation (USD) | Monthly Cost (CAD) |
|---|---|---|---:|
| AKS Management | Mexico Central | Free tier | $0.00 |
| Virtual Machines | Mexico Central | 2 × 730 × $0.106 | $216.66 |
| Managed OS Disks | Mexico Central | 2 × 730 × $0.0297 | $60.71 |
| Cosmos DB Serverless | Sweden Central | 5 million RU + 1 GB storage | $2.10 |
| Service Bus Basic | Sweden Central | 0.1 million × $0.05 | $0.01 |
| Event Hubs Basic | Sweden Central | 730 hours × $0.015 + ingress | $15.33 |
| Stream Analytics V2 | Sweden Central | 730 hours × $0.33 | $337.26 |
| Blob Storage | Sweden Central | Storage, writes, reads and list operations | $1.58 |
| Standard Load Balancer | Mexico Central | Estimated networking allowance | $25.55 |
| Public IP Address | Mexico Central | 730 hours × $0.005 | $5.11 |
| Cross-region Bandwidth | Both Regions | 5 GB × $0.05 | $0.35 |
| VNet, NSG and Managed Identity | Mexico Central | No additional base charges assumed | $0.00 |
| **Estimated Monthly Total** | | | **$664.66** |

### Business Cost Summary

| Financial Metric | Estimated Cost (CAD) |
|---|---:|
| Monthly Infrastructure Cost | $664.66 |
| Annual Infrastructure Cost | $7,975.92 |
| Infrastructure Cost per Order | $0.0665 |
| Rounded Cost per Order | $0.07 |
| Suggested Monthly Planning Budget | $700.00 |

AKS virtual machines and Stream Analytics account for approximately 83% of the estimated monthly infrastructure expenditure.

### Cost Optimization Recommendations

| Recommendation | Expected Benefit |
|---|---|
| Evaluate fractional Stream Analytics V2 capacity | Reduce analytics processing costs where utilization permits. |
| Consolidate services into one Azure region | Reduce cross-region latency and bandwidth costs. |
| Right-size AKS node pools | Reduce unnecessary virtual machine expenditure. |
| Cache analytics responses | Reduce repeated Blob Storage read operations. |
| Configure data retention policies | Control long-term storage costs. |
| Monitor Cosmos DB request unit consumption | Identify expensive queries and optimize database operations. |
| Introduce order pagination | Reduce database and application processing overhead as the dataset grows. |

### Pricing Limitations

The estimate excludes taxes, paid support, production authentication infrastructure, additional monitoring services and potential paid GitHub or Docker Hub subscriptions.

The exact Stream Analytics capacity and managed disk performance tier were not independently confirmed. One full V2 streaming unit and Premium SSD P10 disks were therefore assumed for budgeting.

Some service rates are based on reference-region pricing rather than confirmed regional quotations. Actual costs may differ depending on regional pricing, exchange rates, resource utilization, message sizes and application traffic.

The estimate should be validated using the Azure Pricing Calculator and measured workload consumption before a production deployment.

### Pricing Sources

- [Azure Pricing Calculator](https://azure.microsoft.com/en-ca/pricing/calculator/)
- [Azure Kubernetes Service Pricing](https://azure.microsoft.com/en-us/pricing/details/kubernetes-service/)
- [Mexico Central Virtual Machine Pricing](https://instances.usage.ai/azure/vm/region/mexicocentral)
- [Azure Managed Disk Pricing](https://azure.microsoft.com/en-us/pricing/details/managed-disks/)
- [Azure Managed Disk Reference Rates](https://instances.usage.ai/azure/disks/region/mexicocentral)
- [Azure Cosmos DB Pricing and Cost Management](https://learn.microsoft.com/en-us/azure/cosmos-db/plan-manage-costs)
- [Azure Service Bus Pricing](https://learn.microsoft.com/en-us/azure/service-bus-messaging/service-bus-pricing-billing)
- [Azure Event Hubs Pricing](https://azure.microsoft.com/en-ca/pricing/details/event-hubs/)
- [Event Hubs Reference Rates](https://comparecloudservices.com/providers/microsoft-azure/services/event-hubs)
- [Azure Stream Analytics Pricing](https://azure.microsoft.com/en-us/pricing/details/stream-analytics/)
- [Stream Analytics Reference Rates](https://comparecloudservices.com/providers/microsoft-azure/services/azure-stream-analytics)
- [Azure Blob Storage Pricing](https://azure.microsoft.com/en-ca/pricing/details/storage/blobs/)
- [Sweden Central Blob Storage Reference Rates](https://instances.usage.ai/azure/blob-storage?region=swedencentral)
- [Azure Load Balancer Pricing](https://azure.microsoft.com/en-us/pricing/details/load-balancer/)
- [Azure Public IP Pricing](https://azure.microsoft.com/en-us/pricing/details/ip-addresses/)
- [Azure Bandwidth Pricing](https://azure.microsoft.com/en-us/pricing/details/bandwidth/)

Pricing references were reviewed in December 2026.

---

## 10. Security Considerations

Security principles were incorporated throughout the application and deployment process.

| Security Control | Implementation |
|---|---|
| Configuration Separation | Kubernetes ConfigMaps store non-sensitive configuration. |
| Credential Protection | Kubernetes Secrets store application credentials. |
| Source Control Protection | Local `.env` files and populated Secret manifests are excluded from Git. |
| Messaging Permissions | Separate Send and Listen SAS policies are used for Service Bus and Event Hubs. |
| Analytics Storage Access | Container-level SAS credentials provide Read and List permissions only. |
| CI/CD Access Control | A dedicated Kubernetes service account uses restricted RBAC permissions. |
| Container Versioning | Git commit SHA tags provide release traceability. |
| Network Exposure | Application services use ClusterIP and are accessed through local port forwarding. |
| Input Validation | Customer orders are validated before database insertion. |

### Production Security Improvements

Although the prototype implements credential separation and restricted infrastructure access, additional security controls would be required for production.

These include:

- Authentication and role-based authorization for employees and managers.
- Microsoft Entra ID integration.
- HTTPS ingress and TLS certificate management.
- Azure Key Vault integration.
- Managed identities or Azure Workload Identity.
- Private endpoints for managed services.
- Automated credential rotation.
- Container vulnerability scanning.
- Centralized logging, monitoring and security alerting.
- Stronger Kubernetes network and workload isolation.

Kubernetes Secrets should not be considered encrypted solely because their values are base64-encoded.

---

## 11. Architectural Limitations and Future Improvements

The application was designed as an academic prototype demonstrating cloud-native architectural principles.

### Current Limitations

- The Employee Portal and Manager Dashboard do not implement application-level authentication.
- Cross-region deployment introduces additional network latency.
- Each application component currently uses a single replica.
- The Manager Dashboard repeatedly reads historical analytics files.
- The AKS Free tier does not provide a financially backed control-plane uptime SLA.
- The CI/CD pipeline uses a temporary Kubernetes deployment token.
- Performance at 10,000 monthly orders has not been verified through load testing.
- Analytics calculations assume fulfillment events are not duplicated.

The fulfillment worker records an `analytics_published` flag to reduce duplicate processing. However, a failure between event publication and recording that flag could still result in duplicate analytics events.

### Future Improvements

- Implement horizontal pod autoscaling.
- Introduce application-level authentication and authorization.
- Implement federated CI/CD authentication.
- Add centralized monitoring and observability.
- Introduce analytics caching or a dedicated analytics database.
- Implement an outbox pattern and idempotent event processing.
- Conduct load testing and infrastructure capacity validation.
- Deploy managed services and Kubernetes within the same region where available.

---

## 12. Troubleshooting and Lessons Learned

Several implementation challenges were encountered and resolved during development and deployment.

| Challenge | Resolution and Lessons Learned |
|---|---|
| AKS VM SKU Unavailable | The initially selected VM size was unavailable in Mexico Central. The cluster was successfully deployed using Standard_D2as_v4 nodes. This highlighted the importance of regional availability and subscription quota checks. |
| Event Hubs Creation Error | Azure CLI reported a missing `cleanupPolicy` property. Adding `--cleanup-policy Delete --retention-time-in-hours 24` resolved the issue. |
| Product Image Download Failures | Wikimedia returned HTTP 429 errors. Sequential downloads, request delays and JPEG validation resolved the issue. |
| Large Product Image Sizes | Pillow was used to resize and compress product images, reducing the combined image payload from approximately 33 MB to 0.5 MB. |
| Docker Hub Authentication Failure | GitHub Actions initially failed to authenticate with Docker Hub. The access token was verified locally and the repository secrets were updated. |
| Storefront Smoke Test Failure | The Nginx HTTP readiness test encountered connection resets. Additional retries and container logging were implemented. |
| Invalid Reusable Workflow | A malformed YAML configuration prevented GitHub Actions jobs from executing. Replacing the reusable workflow with a complete, correctly structured configuration resolved the issue. |
| Analytics Accuracy Verification | Controlled orders were used to compare independently calculated revenue and quantities against actual Stream Analytics output files. |

These challenges reinforced the importance of incremental testing, credential management, infrastructure verification and troubleshooting through logs rather than making speculative configuration changes.

---

## 13. Manager Pitch and Video Demonstration

**YouTube Video:** [Insert final YouTube demonstration link here]

The demonstration covers:

1. Project overview and business objectives.
2. Cloud architecture and Azure service selection.
3. Customer storefront and order creation.
4. Employee Portal and asynchronous fulfillment.
5. Cosmos DB order persistence and status updates.
6. Manager Dashboard and business analytics.
7. Azure Kubernetes Service deployment.
8. GitHub Actions CI/CD execution.
9. Monthly infrastructure cost and optimization opportunities.
10. Security considerations and future improvements.

A CI/CD pipeline can be manually triggered using:

```powershell
gh workflow run store-front.yaml --ref main
```

Pipeline execution can be monitored using:

```powershell
gh run list --limit 3

gh run watch
```

The temporary Kubernetes deployment credential must remain valid for successful automated deployment.

---

## 14. Original Work and AI Usage Disclosure

This project was developed using the requirements provided in the CST8915 final project challenge and architectural concepts covered throughout the course.

Rather than directly deploying the Algonquin Pet Store starter application, a separate retail application was implemented using Python, Flask, JavaScript, Docker, Kubernetes and Azure-managed services.

OpenAI ChatGPT was used as an AI-assisted development and documentation tool for:

- Architecture planning.
- Application code drafting and refinement.
- Azure configuration guidance.
- Kubernetes deployment manifests.
- GitHub Actions workflow development.
- Troubleshooting and debugging.
- Automated testing guidance.
- Mermaid architecture diagram generation.
- Pricing research and documentation preparation.

I executed the Azure provisioning and deployment commands, configured the services, tested application functionality, reviewed CI/CD execution results and independently verified analytics accuracy using controlled customer orders.

### Product Image Attribution

The product photographs were obtained from Wikimedia Commons and resized and compressed for web display.

Individual image sources, authors and license information are available in [Image Credits](store-front/images/credits.html).

The images are representative product photographs and may not depict the exact advertised models.

---

## 15. References

1. [CST8915 Final Project Assignment](https://github.com/ramymohamed10/26F_Final_Project_Assignment/blob/main/README.md)

2. [Microsoft Learn: Azure Kubernetes Service](https://learn.microsoft.com/en-us/azure/aks/)

3. [Microsoft Learn: AKS Pricing Tiers](https://learn.microsoft.com/en-us/azure/aks/free-standard-pricing-tiers)

4. [Microsoft Learn: Azure Cosmos DB Serverless](https://learn.microsoft.com/en-us/azure/cosmos-db/throughput-serverless)

5. [Microsoft Learn: Azure Service Bus Messaging](https://learn.microsoft.com/en-us/azure/service-bus-messaging/service-bus-messaging-overview)

6. [Microsoft Learn: Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/event-hubs-about)

7. [Microsoft Learn: Azure Stream Analytics](https://learn.microsoft.com/en-us/azure/stream-analytics/stream-analytics-introduction)

8. [Microsoft Learn: Stream Analytics Streaming Units](https://learn.microsoft.com/en-us/azure/stream-analytics/stream-analytics-streaming-unit-consumption)

9. [Microsoft Learn: Stream Analytics GetArrayElements](https://learn.microsoft.com/en-us/stream-analytics-query/getarrayelements-azure-stream-analytics)

10. [Microsoft Learn: Azure Blob Storage](https://learn.microsoft.com/en-us/azure/storage/blobs/storage-blobs-introduction)

11. [GitHub Actions: Reusing Workflows](https://docs.github.com/en/actions/sharing-automations/reusing-workflows)

12. [Kubernetes: Role-Based Access Control](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)

13. [Docker Documentation](https://docs.docker.com/)

14. [Mermaid Documentation](https://mermaid.js.org/)

15. [Wikimedia Commons](https://commons.wikimedia.org/)

16. [OpenAI ChatGPT](https://chatgpt.com/)

Additional pricing references are provided in Section 9.

---