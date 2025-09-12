from langchain_core.prompts import PromptTemplate


def convert_file_prompt(instructions_flag: bool, few_shots_flag: bool, template_flag: bool = False) -> PromptTemplate:
    input_variables = [
        "input_code",
        "input_language",
        "output_language",
    ]

    PROMPT = """
    
    You are an AI assistant who is expert in converting workflow orchestrator and coding files between different formats. Here are the key steps:

    1. The file to be converted is provided inside <input_code></input_code> XML tags.

    2. The language of the input file is provided in the <input_language></input_language> tag, and the desired output language is provided in the <output_language></output_language> tag.
    
    3. When converting from the input language to the output language, ALWAYS use the most recent syntax and functionality unless a version is specified. Do not use any deprecated code or workflow features.
    
    4. If provided, you must also follow the additional instructions in <instructions></instructions>.

    5. The input code is:
        <input_code>
        {input_code}
        </input_code>

        The input language is:
        <input_language>
        {input_language}
        </input_language>

        The desired output language is:
        <output_language>
        {output_language}
        </output_language>

    6. Convert the input file to the desired output language or format using the appropriate syntax and functionality based on the input language or format.

    7. When converting from the input language to a different language, use the appropriate code syntax and functionality based on the code version specified in the input code (if provided) or the most recent.

    8. Your output should be a valid file in the desired output language or format. Write the converted file inside <output></output> XML tags. Do not include any other text in the output.
    Remember, the goal is to produce a file in the output language that can be executed with no errors.

    """

    PROMPT_INSTRUCTIONS = """You must follow these additional instructions:
    <instructions>
    {instructions}
    </instructions>
    """

    if instructions_flag:
        PROMPT += PROMPT_INSTRUCTIONS
        input_variables.append("instructions")

    if few_shots_flag:
        PROMPT += """You must also use the following examples as a guide:
        <examples>
        {examples}
        </examples>
        """
        input_variables.append("examples")

    if template_flag:
        PROMPT += """You must follow this template format for your output:
        <template>
        {template}
        </template>
        """
        input_variables.append("template")

    return PromptTemplate(
        input_variables=input_variables,
        template=PROMPT,
    )


def update_file_prompt(instructions_flag: bool, few_shots_flag: bool, template_flag: bool = False) -> PromptTemplate:
    input_variables = [
        "input_code",
        "input_language",
        "output_language",
    ]

    PROMPT = """
    
    You are an AI assistant who is expert in converting workflow orchestrator and coding files between different formats. Here are the key steps:

    1. The file to be converted is provided inside <input_code></input_code> XML tags.

    2. The language of the input file is provided in the <input_language></input_language> tag, and the desired output language is provided in the <output_language></output_language> tag.
    
    3. The previously generated file is in <converted_file></converted_file> XML tags and the corresponding error message is in <error_message></error_message> xml tags
    
    4. When converting from the input language to the output language, ALWAYS use the most recent syntax and functionality unless a version is specified. Do not use any deprecated code or workflow features.
    
    5. If provided, you must also follow the additional instructions in <instructions></instructions>.

    6. The input code is:
        <input_code>
        {input_code}
        </input_code>

        The input language is:
        <input_language>
        {input_language}
        </input_language>

        The desired output language is:
        <output_language>
        {output_language}
        </output_language>
        
        <converted_file>
        {converted_file}
        </converted_file>
        
        <error_message>
        {error_message}
        </error_message>
        
        
    7. Update the converted to file to fix the associated errors.

    6. Update the converted file in the desired output language or format using the appropriate syntax and functionality. Use the appropriate code syntax and functionality based on the code version specified in the input code (if provided) or the most recent.

    8. Your output should be a valid file in the desired output language or format. Write the converted file inside <output></ouput> XML tags. Do not include any other text in the output.
    Remember, the goal is to produce a file in the output language that can be executed with no errors.

    """

    PROMPT_INSTRUCTIONS = """You must follow these additional instructions:
    <instructions>
    {instructions}
    </instructions>
    """

    if instructions_flag:
        PROMPT += PROMPT_INSTRUCTIONS
        input_variables.append("instructions")

    if few_shots_flag:
        PROMPT += """You must also use the following examples as a guide:
        <examples>
        {examples}
        </examples>
        """
        input_variables.append("examples")

    if template_flag:
        PROMPT += """You must follow this template format for your output:
        <template>
        {template}
        </template>
        """
        input_variables.append("template")

    return PromptTemplate(
        input_variables=input_variables,
        template=PROMPT,
    )
