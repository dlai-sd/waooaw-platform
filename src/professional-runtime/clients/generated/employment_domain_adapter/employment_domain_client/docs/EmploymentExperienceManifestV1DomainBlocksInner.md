# EmploymentExperienceManifestV1DomainBlocksInner


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**block_id** | **str** |  | 
**version** | **int** |  | 
**fallback_blocks** | **List[str]** |  | 
**kind** | **str** | WC-225 (manifest 1.4.0). KNOWLEDGE is a knowledge pack; CONTEXT_EXTENSION is a block of customer facts written as ext.&lt;block_id&gt;.&lt;field&gt;. | [optional] 
**digest** | **str** |  | [optional] 
**ref** | **str** |  | [optional] 

## Example

```python
from employment_domain_client.models.employment_experience_manifest_v1_domain_blocks_inner import EmploymentExperienceManifestV1DomainBlocksInner

# TODO update the JSON string below
json = "{}"
# create an instance of EmploymentExperienceManifestV1DomainBlocksInner from a JSON string
employment_experience_manifest_v1_domain_blocks_inner_instance = EmploymentExperienceManifestV1DomainBlocksInner.from_json(json)
# print the JSON string representation of the object
print(EmploymentExperienceManifestV1DomainBlocksInner.to_json())

# convert the object into a dict
employment_experience_manifest_v1_domain_blocks_inner_dict = employment_experience_manifest_v1_domain_blocks_inner_instance.to_dict()
# create an instance of EmploymentExperienceManifestV1DomainBlocksInner from a dict
employment_experience_manifest_v1_domain_blocks_inner_from_dict = EmploymentExperienceManifestV1DomainBlocksInner.from_dict(employment_experience_manifest_v1_domain_blocks_inner_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


