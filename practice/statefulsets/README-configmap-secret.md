# Kubernetes ConfigMaps and Secrets -- MySQL StatefulSet Lab

## 1. Purpose

This lab separates MySQL configuration from the StatefulSet manifest:

-   **ConfigMap** stores non-sensitive configuration, such as the
    database name.
-   **Secret** stores sensitive values, such as the MySQL root password.
-   The StatefulSet reads these values into the MySQL container as
    environment variables.

The resources in this lab use the namespace `statefulset-service`.

## 2. Secret manifest

File: `secretconfigmap.yaml`

``` yaml
apiVersion: v1
kind: Secret
metadata:
  name: mysecret
  namespace: statefulset-service
type: Opaque
stringData:
  MYSQL_ROOT_PASSWORD: "root"
```

`stringData` lets you provide the value as plain text in the YAML.
Kubernetes converts it to the encoded `data` representation when storing
the Secret.

> Base64 encoding is not encryption. Protect Secret manifests and use
> appropriate access controls. Do not commit real passwords to a public
> Git repository.

If you use `data` instead of `stringData`, encode the value without a
trailing newline:

``` bash
echo -n 'root' | base64
```

Using `echo` without `-n` adds a newline, which changes the password
value.

## 3. ConfigMap manifest

Example file: `configmap.yaml`

``` yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: mysqldatabase
  namespace: statefulset-service
data:
  MYSQL_DATABASE: "Devops"
```

The key `MYSQL_DATABASE` must match the key referenced by the
StatefulSet.

## 4. StatefulSet environment references

Inside the MySQL container specification, use `secretKeyRef` for the
Secret and `configMapKeyRef` for the ConfigMap:

``` yaml
env:
  - name: MYSQL_ROOT_PASSWORD
    valueFrom:
      secretKeyRef:
        name: mysecret
        key: MYSQL_ROOT_PASSWORD

  - name: MYSQL_DATABASE
    valueFrom:
      configMapKeyRef:
        name: mysqldatabase
        key: MYSQL_DATABASE
```

Important distinction:

  Reference           Reads from
  ------------------- ---------------------------------
  `secretKeyRef`      A key in a Kubernetes Secret
  `configMapKeyRef`   A key in a Kubernetes ConfigMap

The Secret and ConfigMap must exist in the same namespace as the Pod
that consumes them.

## 5. Apply the resources

From the directory containing the manifests:

``` bash
kubectl apply -f configmap.yaml
kubectl apply -f secretconfigmap.yaml
kubectl apply -f statefuleset-deployment.yaml
```

Use the actual filename of your StatefulSet manifest if it differs.

## 6. Verify the resources

Check the ConfigMap:

``` bash
kubectl get configmap mysqldatabase -n statefulset-service
kubectl describe configmap mysqldatabase -n statefulset-service
```

Check the Secret:

``` bash
kubectl get secret mysecret -n statefulset-service
kubectl describe secret mysecret -n statefulset-service
```

Kubernetes intentionally does not display Secret values in `describe`
output.

Check the StatefulSet and Pods:

``` bash
kubectl get statefulset mysql -n statefulset-service
kubectl get pods -n statefulset-service
```

Check the environment variable names and references in the live
StatefulSet:

``` bash
kubectl get statefulset mysql -n statefulset-service -o yaml
```

## 7. Troubleshooting

### Error: `configmap "mysecret" not found`

Likely cause: the StatefulSet is using `configMapKeyRef` for a resource
that is actually a Secret.

Incorrect:

``` yaml
valueFrom:
  configMapKeyRef:
    name: mysecret
    key: MYSQL_ROOT_PASSWORD
```

Correct:

``` yaml
valueFrom:
  secretKeyRef:
    name: mysecret
    key: MYSQL_ROOT_PASSWORD
```

### Error: Secret not found

Check that it exists in the correct namespace:

``` bash
kubectl get secret mysecret -n statefulset-service
```

If it does not exist, create it from the manifest:

``` bash
kubectl apply -f secretconfigmap.yaml
```

Creating a YAML file locally does not create a Kubernetes resource.
`kubectl apply` submits it to the cluster.

### Error: ConfigMap not found

``` bash
kubectl get configmap mysqldatabase -n statefulset-service
```

If missing, apply its manifest:

``` bash
kubectl apply -f configmap.yaml
```

### Inspect Pod events and logs

``` bash
kubectl describe pod mysql-0 -n statefulset-service
kubectl logs mysql-0 -n statefulset-service
```

If the container has restarted, inspect its previous logs:

``` bash
kubectl logs mysql-0 -n statefulset-service --previous
```

Older warning events can remain visible after the underlying problem is
fixed. Check the current Pod status and the latest events before
concluding that the issue still exists.

## 8. What happens when configuration changes?

-   Environment variables populated from a ConfigMap or Secret are set
    when the container starts.
-   Changing the ConfigMap or Secret does not update environment
    variables inside an already-running container.
-   Restart or recreate the affected Pods after changing values that are
    consumed as environment variables.
-   If a Pod is managed by a StatefulSet, deleting that Pod causes the
    StatefulSet controller to create a replacement. Do not delete the
    StatefulSet or PVCs just to restart a Pod.

For a controlled restart after updating the manifests:

``` bash
kubectl rollout restart statefulset/mysql -n statefulset-service
kubectl rollout status statefulset/mysql -n statefulset-service
```

## 9. Why did MySQL data remain after Pod recreation?

The StatefulSet uses `volumeClaimTemplates` to create a separate PVC for
each Pod. The MySQL container mounts its PVC at `/var/lib/mysql`, where
MySQL stores its database files.

When a Pod is recreated with the same StatefulSet identity, Kubernetes
reattaches its existing PVC. Therefore, deleting a Pod does not normally
delete the database files stored on that PVC.

Check the claims:

``` bash
kubectl get pvc -n statefulset-service
```

**Do not delete PVCs when your goal is only to restart or recreate a
Pod.** PVC persistence is not a backup; production databases still need
tested backups and recovery procedures.

Also, the two MySQL StatefulSet replicas have separate PVCs. StatefulSet
does not automatically configure MySQL replication or make the two
databases share data.

## 10. Key takeaways

1.  Use ConfigMaps for non-sensitive application configuration.
2.  Use Secrets for sensitive values such as passwords.
3.  Use `configMapKeyRef` for ConfigMap keys and `secretKeyRef` for
    Secret keys.
4.  The referenced resource and key must exist in the Pod's namespace.
5.  Apply YAML manifests to create or update resources in the cluster.
6.  Environment-variable changes require container restart to take
    effect.
7.  PVCs preserve storage across Pod recreation, but they do not replace
    backups.
