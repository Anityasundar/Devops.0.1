# Kubernetes ResourceQuota Lab with MySQL StatefulSet

## 1. Lab objective

This lab demonstrates how Kubernetes **ResourceQuota** controls the total resource consumption of a namespace.

We use an existing MySQL StatefulSet with two replicas instead of creating a separate sample Deployment. The workload runs in a separate namespace named `resource-limits`, so the original MySQL workload in `statefulset-service` is not changed.

The lab covers:

- Creating a namespace-scoped ResourceQuota.
- Setting CPU and memory requests and limits on containers.
- Tracking Pod count, CPU, memory, PVC count, and requested storage.
- Testing what happens when the Pod quota is exceeded.

## 2. Architecture

Namespace: `resource-limits`

Resources:

- StatefulSet: `mysql`
- Replicas: `2`
- Headless Service: `mysql-service`
- ConfigMap: `mysqldatabase`
- Secret: `mysecret`
- ResourceQuota: `mysql-quota`
- PVCs created by the StatefulSet's `volumeClaimTemplates`

Each MySQL Pod gets its own PVC:

| Pod | PVC | Requested storage |
|---|---|---:|
| `mysql-0` | `mysql-data-mysql-0` | 1Gi |
| `mysql-1` | `mysql-data-mysql-1` | 1Gi |

The StatefulSet creates the PVC objects automatically. A matching StorageClass is needed for dynamic PV provisioning unless PVs are provisioned manually.

> The two MySQL Pods have separate persistent volumes. StatefulSet storage persistence does not, by itself, replicate MySQL data between the two Pods.

## 3. Folder structure

The lab folder contains:

```text
resourcequotas/
├── namespace.yaml
├── resourcequota.yaml
├── configmap.yaml
├── secret.yaml
├── service.yaml
├── statefulset.yaml
└── README.md
```

All namespaced resources in these manifests use the `resource-limits` namespace.

## 4. Namespace

`namespace.yaml`:

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: resource-limits
```

The namespace provides the boundary within which this ResourceQuota is enforced.

## 5. ResourceQuota configuration

`resourcequota.yaml`:

```yaml
apiVersion: v1
kind: ResourceQuota
metadata:
  name: mysql-quota
  namespace: resource-limits
spec:
  hard:
    pods: "2"
    requests.cpu: "1"
    requests.memory: "2Gi"
    limits.cpu: "2"
    limits.memory: "2Gi"
    requests.storage: "3Gi"
    persistentvolumeclaims: "3"
```

### What each field controls

| Field | Configured maximum | Meaning |
|---|---:|---|
| `pods` | 2 | Maximum number of non-terminal Pods in the namespace |
| `requests.cpu` | 1 CPU | Sum of CPU requests across Pods in the namespace |
| `requests.memory` | 2Gi | Sum of memory requests across Pods in the namespace |
| `limits.cpu` | 2 CPU | Sum of CPU limits across Pods in the namespace |
| `limits.memory` | 2Gi | Sum of memory limits across Pods in the namespace |
| `requests.storage` | 3Gi | Sum of storage requested by PVCs in the namespace |
| `persistentvolumeclaims` | 3 | Maximum number of PVC objects in the namespace |

`hard` defines the quota ceilings. ResourceQuota is an admission/accounting control; it does not reserve physical CPU, memory, or disk on the Minikube node.

## 6. Container resources in the StatefulSet

Each MySQL container is configured with:

```yaml
resources:
  requests:
    cpu: "250m"
    memory: "512Mi"
  limits:
    cpu: "1"
    memory: "1Gi"
```

Meaning:

- CPU request `250m` = 0.25 CPU core.
- Memory request `512Mi` = 512 mebibytes.
- CPU limit `1` = up to one CPU core.
- Memory limit `1Gi` = up to 1 gibibyte.

With two replicas, expected aggregate Pod resource accounting is:

| Resource | Per Pod | Two Pods | Quota |
|---|---:|---:|---:|
| CPU requests | 250m | 500m | 1 |
| Memory requests | 512Mi | 1Gi | 2Gi |
| CPU limits | 1 | 2 | 2 |
| Memory limits | 1Gi | 2Gi | 2Gi |

The CPU and memory settings belong under the container's `resources` field. PVC storage belongs under `volumeClaimTemplates[].spec.resources.requests.storage`.

## 7. Apply resources in order

Apply the namespace first:

```bash
kubectl apply -f namespace.yaml
```

Apply the quota before creating Pods:

```bash
kubectl apply -f resourcequota.yaml
```

Create the supporting resources:

```bash
kubectl apply -f configmap.yaml
kubectl apply -f secret.yaml
kubectl apply -f service.yaml
```

Create the StatefulSet:

```bash
kubectl apply -f statefulset.yaml
```

The ResourceQuota is created before the StatefulSet so the quota is in force when the Pods are admitted.

## 8. Verify the workload and quota

Check the StatefulSet, Pods, and PVCs:

```bash
kubectl get statefulset,pods,pvc -n resource-limits
```

Check quota usage:

```bash
kubectl get resourcequota -n resource-limits
kubectl describe resourcequota mysql-quota -n resource-limits
```

With both MySQL Pods and their PVCs created, expected usage is approximately:

| Resource | Expected usage | Hard limit |
|---|---:|---:|
| Pods | 2 | 2 |
| CPU requests | 500m | 1 |
| Memory requests | 1Gi | 2Gi |
| CPU limits | 2 | 2 |
| Memory limits | 2Gi | 2Gi |
| PVCs | 2 | 3 |
| Storage requests | 2Gi | 3Gi |

Actual usage is reported by Kubernetes. PVC usage is based on requested storage, not the amount of data currently stored in MySQL.

## 9. Test case: attempt to create a third Pod

The quota allows only two Pods. The StatefulSet currently requests two replicas.

Attempt to scale it to three:

```bash
kubectl scale statefulset mysql --replicas=3 -n resource-limits
```

Inspect the StatefulSet and Pods:

```bash
kubectl get statefulset mysql -n resource-limits
kubectl get pods -n resource-limits
```

Inspect recent namespace events:

```bash
kubectl get events -n resource-limits   --sort-by=.metadata.creationTimestamp
```

Inspect quota usage again:

```bash
kubectl describe resourcequota mysql-quota -n resource-limits
```

### Expected behaviour

The StatefulSet controller attempts to create `mysql-2`. Kubernetes quota admission should reject the new Pod because the namespace has already reached `pods: "2"`.

The existing `mysql-0` and `mysql-1` Pods should remain running. The StatefulSet may show two ready replicas out of three desired replicas, and an event should report that the Pod quota was exceeded.

The exact event wording and status display can vary by Kubernetes version. Confirm the actual result using the commands above.

## 10. Restore the original replica count

After recording the test result, scale back to two replicas:

```bash
kubectl scale statefulset mysql --replicas=2 -n resource-limits
```

Verify:

```bash
kubectl get statefulset,pods,pvc -n resource-limits
kubectl describe resourcequota mysql-quota -n resource-limits
```

## 11. Important concepts learned

### ResourceQuota

Controls aggregate resource consumption within a namespace.

### Requests and limits

- **Request:** resource amount used by Kubernetes for scheduling and quota accounting.
- **Limit:** maximum CPU or memory a container may consume, subject to Kubernetes runtime enforcement.

### PVC count and storage quota

- `persistentvolumeclaims` controls the number of PVC objects.
- `requests.storage` controls the sum of storage requested by PVCs.

They are separate quota dimensions.

### StatefulSet storage

`volumeClaimTemplates` automatically creates one PVC per StatefulSet replica. For this lab, separate PV and PVC manifests are not required when dynamic provisioning is available.

### ResourceQuota vs LimitRange

- **ResourceQuota:** aggregate limits across a namespace.
- **LimitRange:** defaults and per-container, per-Pod, or per-PVC minimum/maximum constraints.

A Service is not required for ResourceQuota itself. The headless Service is retained here because the MySQL StatefulSet uses it as its governing Service through `serviceName: mysql-service`.

## 12. Cleanup (only when the lab is no longer needed)

Deleting the namespace removes its namespaced resources, including the StatefulSet, Pods, Service, ConfigMap, Secret, ResourceQuota, and PVC objects:

```bash
kubectl delete namespace resource-limits
```

**Warning:** Do not run this if you need the lab or its MySQL data. Whether the underlying PV and stored data are retained or deleted depends on the PV reclaim policy and storage provisioner. Check the PVCs, PVs, and reclaim policy before deleting the namespace if the data matters.

The original namespace `statefulset-service` is separate and is not targeted by these lab commands.
