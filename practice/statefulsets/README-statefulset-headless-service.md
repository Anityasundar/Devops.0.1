# MySQL StatefulSet with Headless Service

## 1. What we built

We deployed MySQL on Kubernetes using a **StatefulSet** and a **Headless
Service**.

  Item               Value
  ------------------ -----------------------
  Namespace          `statefulset-service`
  StatefulSet        `mysql`
  Replicas           `2`
  Pods               `mysql-0`, `mysql-1`
  Headless Service   `mysql-service`
  Database created   `Devops`
  Table created      `employees`

Both MySQL pods reached the `Running` state. Each pod received its own
PersistentVolumeClaim (PVC), so its storage is separate and persists
independently of the pod.

## 2. Why StatefulSet?

A StatefulSet is useful for applications that need stable identities and
persistent storage, such as databases.

Unlike ordinary Deployment pods, StatefulSet pods have predictable
names:

-   `mysql-0`
-   `mysql-1`

Each pod keeps its own identity when it is recreated. Its associated PVC
can be reattached when the pod is rescheduled, subject to the storage
configuration.

**Important:** Two MySQL StatefulSet replicas do not automatically form
a replicated or highly available MySQL database. In this lab, we created
two separate MySQL instances with separate storage. Database replication
and failover require additional configuration.

## 3. Why a Headless Service?

The service `mysql-service` is a Headless Service. It is configured with
`clusterIP: None`.

A normal ClusterIP Service provides a virtual IP and load-balances
traffic to matching pods. A Headless Service does not provide a virtual
cluster IP. Instead, Kubernetes DNS can return the individual pod
addresses.

This is useful with StatefulSets because each pod can be addressed by
its stable DNS name.

Typical in-cluster DNS names are:

-   `mysql-0.mysql-service.statefulset-service.svc.cluster.local`
-   `mysql-1.mysql-service.statefulset-service.svc.cluster.local`

These names assume the StatefulSet's governing service is
`mysql-service` and the cluster DNS domain is the Kubernetes default,
`cluster.local`.

## 4. Persistent storage

Each StatefulSet replica has its own PVC.

-   `mysql-0` uses its own PVC.
-   `mysql-1` uses its own PVC.

This keeps the data directories separate. Deleting or recreating a pod
does not normally delete its PVC. PVC retention and underlying data
retention also depend on the StatefulSet and storage reclaim policies.

## 5. Database work completed

Inside MySQL, we:

1.  Created the database `Devops`.
2.  Created the table `employees`.
3.  Inserted employee data.
4.  Added/updated an employee email value.

Example commands to inspect the database:

``` sql
SHOW DATABASES;
USE Devops;
SHOW TABLES;
DESCRIBE employees;
SELECT * FROM employees;
```

Example of the correct SQL syntax for updating an employee's email:

``` sql
UPDATE employees
SET email = 'employee@example.com'
WHERE id = 1;
```

## 6. Useful Kubernetes commands

Run these from a terminal with the correct Kubernetes context:

``` bash
# Check StatefulSet and pods
kubectl get statefulset -n statefulset-service
kubectl get pods -n statefulset-service -o wide

# Check the Headless Service
kubectl get svc mysql-service -n statefulset-service
kubectl describe svc mysql-service -n statefulset-service

# Check persistent volume claims
kubectl get pvc -n statefulset-service

# Inspect StatefulSet details
kubectl describe statefulset mysql -n statefulset-service

# View logs for each MySQL pod
kubectl logs mysql-0 -n statefulset-service
kubectl logs mysql-1 -n statefulset-service

# Check DNS records from a temporary pod (if DNS utilities are available)
kubectl run dns-check --image=busybox:1.36 -n statefulset-service --restart=Never --rm -it -- nslookup mysql-service
```

## 7. Key takeaways

-   **StatefulSet** manages pods with stable identities and ordered
    names.
-   **Headless Service** enables DNS-based discovery of individual
    StatefulSet pods.
-   **PVCs** provide persistent storage, with a separate claim for each
    replica.
-   StatefulSet does not automatically configure database replication.
-   A Headless Service is not a replacement for every normal Kubernetes
    Service; the service type depends on how clients need to reach the
    application.

## 8. Lab status

**Completed:** Two MySQL StatefulSet pods were running, the Headless
Service was created, each pod had its own PVC, and the `Devops` database
with the `employees` table was created and tested.

**Possible next practice:** Verify each pod's DNS name and storage
claim, then learn how database replication differs from simply running
multiple StatefulSet replicas.
