import yamale

# Define the schema and the YAML file paths
schema = yamale.make_schema("parent_handler/config-schema.yml")
data = yamale.make_data("parent_handler/config.yml")

# Validate the data against the schema
try:
    yamale.validate(schema, data)
    print("YAML configuration is valid.")
except yamale.YamaleError as e:
    print("Validation failed!\n")
    for result in e.results:
        for error in result.errors:
            print(error)
